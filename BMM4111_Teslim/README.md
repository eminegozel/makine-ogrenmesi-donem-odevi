# BMM4111 · Formula 1, 2018–2025

## Kurulum ve çalıştırma

Python 3.12 ile bu klasörde sanal ortam oluşturun. Windows PowerShell için ilk iki komut aşağıdadır. macOS'ta python3 -m venv .venv ve source .venv/bin/activate kullanın.

~~~text
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -X utf8 run_nested.py
python -X utf8 check_five.py
python -X utf8 test_circuit_layout.py
python -X utf8 audit_verified.py
~~~

SQLite dosyasını yeniden oluştururken veri tabanı görüntüleyicilerini kapatın. Python optimizasyonunu açmayın. Paket kurulumundan sonra arşiv tam ise indirme gerekmez. Ham dosyaların özgün baytları ve satır sonları korunmalı. Girdi değişirse denetim durur. Ana komut, ortak veri tabanını oluşturur, sınıflandırma ve regresyon deneylerini çalıştırır ve kümeleme sonuçlarını üretir. audit_verified.py tabloları geçici klasörde yeniden üretir ve karşılaştırır. 

## Kaynaklar ve kapsam

[TracingInsights](https://github.com/TracingInsights) sezon depolarındaki tur ve pist verileri ile [Stats](https://github.com/TracingInsights-Archive/Stats) sonuç ve sıralama kayıtları kullanıldı. Yerel kaynak listeleri data/source_manifest.json, data/raw_results/source_manifest_2018_2025.json, data/qualifying_2018_2025.json ve reports/geometry/inputs.csv içindedir. Kaynak depoların MIT ve Apache 2.0 lisans dosyaları data/raw ve data/raw_results altında yer alır. Arşivin 2026 satırları deney dışında kalır. 

[Ortak SQLite](data/F1_2018_2025.sqlite) içinde yarış, katılımcı, tur ve profil tabloları race_id, driver ve lap_number anahtarlarıyla bağlanır. 2018–2021 geçmiş bağlamı sağlar. 2022–2025 döneminde 80 geliştirme ve 12 ayrılmış yarış kullanılır. Test yarışları daha önce incelendi. Karşılaştırmalar geriye dönüktür. 2025 içindeki ilk bölme üç bitiriş grubuyla tabakalanmış ve yarış bazında sabitlenmiştir. Beş sınıfın oranları ayrıca kontrol edildi. Ana deneyde sezon kronolojisi zorunlu tutulmaz.

## Sonuçları okuma

- [Beş sınıf](reports/five_class/metrics.csv) için five_class.py kullanılır. Sınıflar sırayla 1., 2., 3., 4–10 ve 11+. 0–4 kodları bu sırayı izler. Girdiler yarış öncesindeki kayıtlı katılımcılar üzerinden hesaplanır. Altı göreli özellik, start farkı, sıfır start kodu, sıralama farkı, Q3 farkı, form farkı ve bunun pist geçmişiyle etkileşimidir. Eksik karşılaştırma ilgili farka katkı yapmaz. Doğrudan model rakiplere göre farkları pilot başına ortalar. Ölçekleyici ve model her katta eğitimle öğrenilir. Olasılıkları yarıştaki 1, 1, 1, 7 ve kalan pilot kontenjanlarına atamak için doğrusal atama kullanılır. İkili sıra modelleri ayrıca karşılaştırılır.
- [Seçim](reports/five_class/selection.json) için beş dış, üç iç kat, yarış grupları ve Macro F1 kullanılır. final_cv eğitimde üç katlı seçimdir. held12 ana testtir. season25 ayrı kronolojik denetimdir. Bu iki deneyin test dönemi örtüşür. Eski tur 20 hazırlık tablosu nihai sınıflandırmaya girmez.
- [Regresyon](reports/nested_verified/regression_metrics.csv) için seçim ölçütü RMSE. Hava ölçümü tur başlangıcında veya daha önce, en fazla 120 saniye eski olmalıdır. Turdaki bayraklar ve geçerlilik filtreleri bilindiği için koşullu süre tahminidir. Ridge eksik sayısal sütunları dışlayan eğitim alt modelleri, orman yerleşik eksik değer yönlendirmesi kullanır. Geometrik ölçümler eksikse veya o pist için eğitimde harita desteği yoksa geometrisiz model kullanılır. Harita kaydının tarihi yayın tarihini kanıtlamaz. [Grafik](reports/nested_verified/ridge.png) ve [20 örnek nokta](reports/nested_verified/draw.csv).
- [Kümeleme](reports/nested_verified/profiles.csv) 2022–2024 döneminden 1.192 pilot–yarış profilinin yedi değişkenini standartlaştırır. K-Means k=2–8, en yüksek ortalama silhouette, seed 42 ve 20 başlangıç kullanır. Sonuçlar sürücü kişiliğini göstermez.

