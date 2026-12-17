# BMM4111 · Formula 1 yarış analizi

[**Teslim dosyaları**](BMM4111_Teslim/) · [Kurulum ve çalıştırma](BMM4111_Teslim/README.md)

Sınıflandırma, regresyon ve kümeleme deneyleri için önce `cd BMM4111_Teslim` komutuyla teslim klasörüne geçin. Veri, kod ve sonuçlar bu klasörde yer alıyor.

---

## Önceki kurulum notları (arşiv)

# F1 makine öğrenmesi ödevi

Windows ve Apple Silicon Mac üzerinde Python 3.12 ile çalışılacak ortak proje.
Çalışma planı: [CALISMA_PLANI.md](CALISMA_PLANI.md). Veri açıklaması ve kaynaklar:
[data/README.md](data/README.md), [data/RESULT_MATCHING.md](data/RESULT_MATCHING.md).
Henüz ödev modelleri eğitilmedi. Kurulum kontrolündeki küçük yapay veri yalnızca
paketlerin çalıştığını sınar; rapora yazılacak bir deney veya F1 sonucu değildir.

## Windows

Python 3.12.10: https://www.python.org/downloads/release/python-31210/
GitHub Desktop: https://desktop.github.com/download/

İlk kurulumda `setup_windows.cmd` dosyasını çift tıklayın.
Sonraki açılışlarda `start_windows.cmd` dosyasını çift tıklayın.
Tarayıcıda JupyterLab açılır; Python 3 defteri oluşturabilir veya proje dosyalarını düzenleyebilirsiniz.
Çalışma bitince kaydedin, Jupyter terminalinde Ctrl+C ile sunucuyu kapatın.

## Mac M1 / 8 GB

Bu paket seçimi için macOS 12 veya üzeri kullanın.

1. Python 3.12.10 sayfasındaki **macOS 64-bit universal2 installer** paketini kurun.
2. GitHub Desktop'ın **Apple silicon** sürümünü kurun ve Windows ile aynı hesaba girin.
3. Projenin GitHub'a gönderilmesi tamamlanınca Desktop'ta File → Clone repository
   ile projeyi indirin. Henüz uzak depo oluşturulmadıysa senkronizasyon başlamış değildir.
4. Terminal'e `cd ` yazıp Finder'daki proje klasörünü Terminal'e sürükleyin ve Enter'a basın.
5. İlk sefer `bash setup_mac.command` çalıştırın.
6. Her çalışma başlangıcında `bash start_mac.command` çalıştırın.

Pip sertifika hatası verirse Applications/Python 3.12 içindeki
`Install Certificates.command` dosyasını çalıştırıp kurulumu tekrar deneyin.
Rosetta veya ayrı bir GPU paketi gerekmiyor. Windows'taki `.venv` Mac'e kopyalanmaz;
her makine kendi ortamını aynı requirements.txt üzerinden oluşturur.

## İki bilgisayarda çalışma düzeni

GitHub Desktop'ta başlangıçta **Fetch origin**, varsa **Pull origin**.
İş bitince dosyaları kaydedin; Desktop'ta değişikliklere bakın,
açıklama yazıp **Commit**, ardından **Push origin** yapın.
Diğer bilgisayara geçmeden önce Push tamamlanmış olsun.
GitHub otomatik canlı eşitleme yapmaz. Aynı dosyayı iki bilgisayarda eşzamanlı
değiştirmek birleştirme gerektirebilir.

Kod, veri, kaynak/lisans dosyaları ve rapor notları depoya alınabilir.
Mevcut data klasörü yaklaşık 118 MB; en büyük tek dosya yaklaşık 51.7 MB.
İlk aktarım daha uzun sürer. Ham veriyi her çalışmada yeniden indirmeyin veya
CSV dosyasını Excel'den üzerine kaydetmeyin.
`.venv`, geçici dosyalar, yerel kontrol çıktıları ve model dosyaları Git'e alınmaz.
Ödev grafiklerini paylaşmak için ileride `reports/figures/` kullanılabilir.
Verilerin kendi kaynak lisansları geçerlidir; bu README onlara yeni bir lisans vermez.

## Bellek ve tekrar üretilebilirlik

M1/8 GB için deneyleri sırayla, CV aramalarını başlangıçta `n_jobs=1` ile çalıştırın.
Çok sayıda Jupyter kernelini açık bırakmayın. ANN için scikit-learn MLP kullanılabilir;
bu kurulum TensorFlow veya PyTorch gerektirmez.
Doğrudan paket sürümleri requirements.txt içinde sabitlenmiştir; işletim sistemine
özgü alt bağımlılıklar farklı olabilir. İşletim sistemleri arasında son ondalığa
kadar aynı sonuç garanti edilmez; deneylerde tohumları sabitleyeceğiz.

Kurulum kontrolü: `.venv/bin/python check_environment.py` (Mac),
`.venv\Scripts\python.exe check_environment.py` (Windows).
Kontrol çıktıları `artifacts/` altında yerel tutulur.
Ham JSON → CSV aktarım doğrulaması: aynı Python ile `verify_csv_transfer.py`.
`prepare_data.py` ve `audit_results.py` veri toplama betikleridir; günlük açılış
komutları değildir. Yeniden çalıştırmak kaynakların güncel sürümlerini alabilir.
