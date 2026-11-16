"""Compare every exported cell with downloaded, hash-verified source JSON."""
import ast, csv, hashlib, json
from pathlib import Path

root=Path(__file__).resolve().parent
tree=ast.parse((root/'prepare_data.py').read_text(encoding='utf-8'))
mapping=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='mapping' for t in n.targets))
manifest=json.loads((root/'data/source_manifest.json').read_text(encoding='utf-8'))
def representation(value):
    if value is None or (isinstance(value,str) and value.strip().lower() in ('none','nan','null','')): return ''
    return str(value)
errors=[]; cells=0; count=0; hashes=0; seen=set(); missing=0; extras=set()
with (root/'data/processed/f1_laps_2018_2026.csv').open(encoding='utf-8-sig',newline='') as f:
    reader=csv.DictReader(f)
    expected_fields=['season','event','race_id','period_role']+list(mapping.values())
    assert reader.fieldnames==expected_fields, 'Header mismatch'
    for m in manifest:
        if m['status']!='ok': continue
        blob=(root/'data/raw'/str(m['year'])/m['event']/'session_laptimes.json').read_bytes()
        assert hashlib.sha256(blob).hexdigest()==m['sha256'], 'Raw hash mismatch'
        hashes+=1; source=json.loads(blob); n=len(source['lap'])
        assert all(len(v)==n for v in source.values())
        assert set(mapping)<=set(source)
        extras.update(set(source)-set(mapping))
        for i in range(n):
            actual=next(reader,None)
            assert actual is not None, 'CSV ended early'
            y=m['year']; event=m['event']
            expected={'season':str(y),'event':event,'race_id':f'{y}_{event}','period_role':'historical' if y<2022 else 'train_candidate' if y<=2024 else 'test_candidate' if y==2025 else 'external_2026'}
            expected.update({dst:representation(source[src][i]) for src,dst in mapping.items()})
            key=(expected['race_id'],expected['driver'],expected['lap_number'])
            assert key not in seen,'Duplicate key';seen.add(key)
            for col in expected_fields:
                cells+=1
                if expected[col]!=actual.get(col): errors.append({'excel_row':count+2,'column':col,'expected':expected[col],'actual':actual.get(col)})
            count+=1
    assert next(reader,None) is None,'Extra CSV rows'
report={'rows_checked':count,'columns_checked':len(expected_fields),'cell_comparisons':cells,'raw_hashes_verified':hashes,'mismatched_cells':len(errors),'errors':errors[:50],'source_columns_retained':len(mapping),'added_columns':expected_fields[:4],'source_columns_omitted':sorted(extras),'scope':'Local original CSV versus downloaded snapshot; not a user-saved Excel workbook or upstream timing accuracy.'}
(root/'data/processed/transfer_verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2))
assert not errors
