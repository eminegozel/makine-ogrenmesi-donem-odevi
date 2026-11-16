# F1 yarış tur verisi

## İlk kontrol sonucu

193 yarış dosyasından 213.132 satır ve 33 sütun oluşturuldu. İndirme hatası ve tekrarlanan yarış-pilot-tur anahtarı bulunmadı. Ham JSON dosyaları toplam 62.692.947 bayttır.

Tur süresi 497, lastik hamuru 1.338, lastik yaşı 1.816, pist durumu 1.443 kayıtta eksik. Hava alanlarında boş değer bulunmaması ölçümlerin her durumda doğru veya güncel olduğunu kanıtlamaz. Pit giriş/çıkış zamanlarının çoğu turda boş olması normaldir. 430 tur 300 saniyeden uzundur; silinmeden korunmuştur.

Sezon satır sayıları: 2018: 22.342; 2019: 23.676; 2020: 18.436; 2021: 23.758; 2022: 23.577; 2023: 24.422; 2024: 26.606; 2025: 26.692; 2026: 23.623. Bu sayılar temizlenmiş model örneği sayısı değildir.

Kaynak: https://github.com/TracingInsights adresindeki 2018–2026 sezon depoları.
Yalnızca Grand Prix klasörlerinin Race/session_laptimes.json dosyaları alınır.
Sprint, antrenman, sıralama, ses, görsel ve ayrıntılı telemetri indirilmez.
Her kaynak, indirme anındaki commit kimliğine sabitlenmiştir; URL ve SHA256 değerleri source_manifest.json içindedir. Lisanslar raw/<sezon>/LICENSE içinde korunur; 2018 için aynı sabit commit'ten alınan LICENSE-MIT ve LICENSE-APACHE dosyaları bulunur.

## Dosyalar

- processed/f1_laps_2018_2026.csv: Her satır bir yarışta bir pilotun bir turudur. UTF-8 BOM, virgülle ayrılmış CSV.
- processed/audit.json: Sayılar, eksikler, hatalı indirmeler ve inceleme gerektiren değerler.
- raw/: İndirilen özgün JSON dosyaları, değiştirilmeden saklanır.

## Yapılan hazırlık

Alan adları anlaşılır ve birimleri belirli olacak şekilde değiştirildi. None/null/nan/boş metinler boş değere dönüştürüldü. Kaynak sütun uzunlukları doğrulandı. Yarış-pilot-tur anahtarları kontrol edildi; tekrarlanan anahtar varsa ek kayıtlar duplicate_keys_review.csv dosyasına ayrılır ve kullanımdan önce karşılaştırılmalıdır.

42 kaynak alanından 29 alan korundu; sezon, yarış, yarış kimliği ve dönem rolü eklendi. Mini sektör dizileri, tekrar niteliğindeki zaman damgaları, kişisel en iyi tur bayrağı ve hız kapanı ölçümleri ilk kapsamın dışında tutuldu; ham veride korunur.

## Dönemler

- 2018–2021 historical: Ek tarihsel deneyler için saklanır.
- 2022–2024 train_candidate: İlk eğitim ve doğrulama adayı.
- 2025 test_candidate: Bağımsız test adayı; model seçimi için kullanılmamalı.
- 2026 external_2026: Ayrı dönem kontrolü; tamamlanmış sezon varsayılmaz.

Bu ayrım başlangıç tasarımıdır. Eğitim içindeki doğrulama da yarış ve zaman sırasını korumalıdır. Aynı yarışın turları rastgele eğitim/teste dağıtılmamalıdır. Tüm sezonları birleştirmek, dönem farklarının ortadan kalktığı anlamına gelmez.

## Henüz yapılmayanlar

Bu dosya sadeleştirilmiş kaynak tablosudur; doğrudan modele verilecek özellik matrisi değildir. Hedefler, geçmiş tur özetleri, veri sızıntısı kontrolleri, eksik değer doldurma ve ölçekleme henüz uygulanmadı. Bunlar eğitim ayrımından sonra tasarlanmalıdır.

Uzun turlar, pit turları, yağmur ve güvenlik aracı turları otomatik silinmedi. Uzun süre gerçek bir yarış kesintisini gösterebilir. generated_lap, accurate_lap ve deleted_lap alanları inceleme için korunur; alanların anlamı doğrulanarak göreve özgü filtreler seçilmelidir. Eksik değerler sıfırla doldurulmadı.

Bir sonraki tur süresi tahmin edilirken gelecek turun sektörleri, hava bilgileri veya pit olayları girdi yapılamaz. Kaynak weather alanları ilgili turun içinde ölçülmüş olabilir: tahmin anından sonraki ölçümler kullanılmamalıdır. Pit hedefinin gelecek gözlem aralığı eksikse otomatik olarak 'pit yok' etiketi verilmemelidir. Yarış sonu ve yarıştan çekilme durumları ayrıca ele alınmalıdır.

tyre_age_laps lastik aşınma yüzdesi değildir. track_status metin olarak okunmalıdır; birleşik durum kodları olabilir. Tarih, kimlik ve period_role alanları otomatik model girdisi değildir. İki görevin hedeflerinin birbirine girdi olmaması ödev yönergesine göre ayrıca kontrol edilmelidir.

## Yeniden üretim

Çalışma klasöründeki prepare_data.py indirmeyi ve kaynak tablosunu üretir. Yeniden çalıştırma güncel commitleri seçer; aynı sürümü korumak için mevcut raw klasörü ve source_manifest.json birlikte saklanmalıdır.
