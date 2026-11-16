# Sonuç eşleştirme ve yarı mesafe adayları

Kaynak: https://github.com/TracingInsights-Archive/Stats
Sabit kaynak commit'i ve dosya URL'leri raw_results/source_manifest.json içinde; MIT lisansı raw_results/LICENSE içinde saklanır. Sonuçlar Jolpica/Ergast biçimindeki arşiv kayıtlarıdır; FIA dokümanlarıyla bağımsız olarak doğrulanmış değildir.

2022–2025 dönemindeki 92 yarışın sonuçları indirildi. Eşleştirme sezon + normalize edilmiş yarış adı + pilot koduyla yapıldı. São Paulo/Brazilian ve Mexico City/Mexican adları açık eşleme kuralıyla uzlaştırıldı. Her dosyanın sezonu ve yarış adı doğrulandı; her pilot-yarış anahtarı benzersiz. Ek olarak ham tur kaydındaki araç numarası ile sonuçtaki araç numarası karşılaştırıldı: 1.833 kontrolün tamamı eşleşti.

Tur tablosundaki 1.833 pilot-yarış kaydının tamamı sonuçlarla eşleşti. Sonuçlarda olup tur tablosunda bulunmayan beş kayıt: 2022 Suudi Arabistan MSC ve TSU, 2023 Katar SAI, 2023 Singapur STR, 2024 São Paulo ALB. Kaynak durumları sırasıyla Withdrew, Power Unit, Did not start, Withdrew, Did not start. Bunlar otomatik eşleştirme hatası olarak değerlendirilmedi; tur olmadığı için aday yapılmadı.

## Gözlem tanımı

Her pilot için planlanan yarış tur sayısının yarısına yukarı yuvarlanmış turu tamamladığı an seçildi: ceil(total_laps/2). total_laps, aynı sabitlenmiş TracingInsights sezon kaynağının session_info.json dosyasından alındı; yarış sonunda kazananın tamamladığı mesafeden türetilmedi.

Bu tanım aynı duvar saati anında bütün pilotları değerlendirmez. Yarış yarıda kesilirse bazı pilotlar planlanan orta noktaya hiç ulaşmayabilir. Aday kaydın sonradan üretilmemiş olması ve tur bitiş zamanının bulunması şart koşuldu. Tur süresi doğruluk filtresi uygulanmadı; pit turları atılmadı. Sonradan çekilme veya diskalifiye olma durumuna göre pilotlar çıkarılmadı.

| Sezon | Yarış | Pilot-yarış | Orta nokta adayı |
|---|---:|---:|---:|
| 2022 | 22 | 438 | 400 |
| 2023 | 22 | 438 | 408 |
| 2024 | 24 | 478 | 444 |
| 2025 | 24 | 479 | 445 |

Eğitim adayı: 1.252 kayıt / 68 yarış. Test adayı: 445 kayıt / 24 yarış. Eğitim sonuç sıra grupları: 1–3: 204; 4–10: 476; 11+: 572. Sonuç sırası bütün adaylarda mevcut. Eğitimde iki lastik hamuru ve iki lastik yaşı eksik; bunlar burada doldurulmadı. Bağımsızlık birimi yarış olduğundan 1.252 kaydı tamamen bağımsız örnekler gibi yorumlamamak gerekir. CV katlarındaki eğitim sayısı bundan daha az olacaktır.

## Hedef ve sızıntı

finish_group, sonuç tablosunun sayısal position/result_order alanından üretilen sonuç sıra grubudur. Gerçek puan miktarı veya resmi 'classified' statüsüyle özdeş değildir; position_text ve finish_status denetim için tutulur. Yarıştan çekilen herkesin otomatik olarak 11+ olacağı varsayılmaz.

midpoint_candidates_2022_2025.csv bir denetim tablosudur; henüz model girdisi değildir. Sonuç sırası, sonuç grubu, bitiş durumu, position_text, tur süreleri, sektör süreleri ve zaman damgaları gibi hedef/sonuç bilgileri içerir. Bütün sütunlar birden X'e verilmemelidir. Özellikler sonraki adımda açık izin listesiyle seçilmelidir. Girdi hava ölçümünün aday tur bitişinden sonra olmaması ayrıca doğrulanmalıdır. Yarış ortası sıra bilgisi kullanılırsa bunun resmi bitiriş sırasından ayrı, o anda bilinen bir değişken olduğu belirtilmelidir.

Test hedeflerinin sınıf dağılımı veya ilişkileri model seçimi için incelenmedi. Yalnız eşleşme, kapsam ve hedef bulunabilirliği kontrol edildi. Henüz model veya scaler/imputer eğitilmedi.

## Yeniden üretme

audit_results.py bu denetimi üretir. Mevcut kaynaklar commit kimlikleri ve hash değerleriyle kayıtlıdır; script yeniden çalıştırıldığında Stats deposunun o günkü commit'ini seçer. Mevcut denetimin tam kaynak sürümü için raw_results klasörü ve manifest birlikte korunmalıdır.
