# BMM4111 F1 proje çalışma planı

Plan tarihi: 15 Kasım 2026. Son teslim: 20 Aralık 2026, 23:59 (Türkiye saati).
İç hedefler: 8 Aralık sonuçları sabitleme, 14 Aralık el yazısını bitirme, 18 Aralık dijital teslim. 19–20 Aralık yalnız beklenmedik sorunlar için tampon.

Bu belge çalışma planıdır; teslim edilecek rapor metni değildir. Rapor öğrenci tarafından anlaşılmış sonuçlardan kendi cümleleriyle el yazısıyla hazırlanacaktır.

## Kapsam ve mevcut durum

Tek çalışma veri kümesi: TracingInsights sezon tablolarından hazırlanan F1 tur verisi; sonuç hedefi için Stats sonuç tablolarıyla anahtar üzerinden zenginleştirilir. Görevler bu kaynaktan farklı temsiller üretir. Dış sonuç ekleme ve pilot–yarış özetleme açıkça belgelenir. Yönerge aynı veri kümesini ister; aynı kaynak/satır düzeyi konusunu ayrıca açıklamaz. Bunların kesin öğretim üyesi onayı varmış gibi davranılmaz.

Mevcut ana CSV 2018–2026 döneminden 193 yarış, 213.132 kayıt ve 33 sütun içerir. 29 alan kaynaklardan aktarılmış, 4 kimlik/plan alanı eklenmiştir. Kaynak dosyalar saklanır. 7.033.356 hücre karşılaştırmasında aktarım uyuşmazlığı bulunmamıştır; bu kaynak ölçümlerinin hatasız olduğunu kanıtlamaz.

2022–2025 sonuç eşleştirmesi hazırdır. Yarı mesafe adayları 2022–2024 için 1.252, 2025 için 445 kayıttır. 2018–2021 sonuç eşleştirmesi henüz yapılmadı. Model eğitimi, CV, nihai test ve rapor tamamlanmış değildir. 2026 ayrı dönem olarak tutulur; zorunlu deney kapsamına alınmaz.

## Üç görev

### Sınıflandırma

Soru: Pilot planlanan yarış mesafesinin yarısını tamamladığında bilinen bilgilerle sonuç sıra grubu tahmin edilebilir mi?
Gözlem: Bir pilot–yarış için tek kayıt, ceil(planlanan_tur/2) turunun sonunda. Pilotlar bu noktaya farklı zamanlarda ulaşır; liderin yarı mesafesinde alınmış ortak zaman fotoğrafı değildir. Bu noktaya ulaşmayan pilotlar kapsam dışında kalır; sonradan çekilen pilotlar sonuçlarına bakılarak elenmez.
Hedef: Kaynak sonuç tablosundaki sıra üzerinden 1–3, 4–10, 11+. Bunlar gerçek puan miktarı veya classified statüsüyle eş anlamlı değildir. Son turdaki position nihai sonuç yerine kullanılmaz. Diskalifiye ve sıra metni/nümerik sıra tutarlılığı denetlenir.

Girdi adayları: takım, yarış/pist, sezon, o andaki lastik türü/yaşı/yeni olma işareti, stint, tur numarası, o ana kadar bilinen hava/pist koşulları, o ana kadar doğrulanmış pit sayısı. En az sekiz anlamlı girdi korunur; kimlik veya hedef sütunu özellik sayısını şişirmek için sayılmaz. Pilot kimliği ve mevcut sıra isteğe bağlı, yalnız doğrulamada incelenen ek deneylerdir. İlk sürüm sade tutulur; mevcut sıra kullanılırsa final sıra değil, tahmin anında bilinen ayrı değişken olduğu açıklanır.

Yasak girdiler: final sonuç sırası, finish_group, bitiş durumu, yarış sonu puanı/özeti; diğer görevin hedefi olan tur süresi ve türevleri, sektör süreleri, bunları açığa çıkaran zaman damgaları. Tam yarış lastik profili de yarış ortası sınıflandırmasına verilmez. Tahmin anından sonraki hava ölçümleri kullanılmaz.

Modeller: Random Forest ve MLPClassifier (ANN). Baseline: eğitimde en sık sınıf. ANN için küçük ağlarda önceden sınırlı deneme: örneğin (16,), (32,) mimarileri ve iki düzenlileştirme değeri. Kesin aralık ilk çalışma süresi kontrolünden sonra ve teste bakmadan sabitlenir. Rastgele satır ayıran gizli doğrulama/early stopping seçenekleri denetlenir.
Seçim ölçütü: macro-F1. Çıktılar: accuracy, macro precision, macro recall, macro-F1, karmaşıklık matrisi, eğitim/CV/test karşılaştırması ve ANN ayar etkisi. Eğitimde iyi/testte düşük sonuç aşırı uyum açısından yorumlanır; yüksek skor garantisi verilmez.

### Regresyon

Soru: Bilinen tur koşullarından pit dışındaki güvenilir bir turun süresi tahmin edilebilir mi?
Gözlem: pilot–tur. Hedef: lap_time_s. Bu ileriye dönük canlı tur tahmini değildir; aynı tur koşulları bilinen bir koşullu tahmindir.
Girdi adayları: takım, pist/yarış, sezon, lastik türü/yaşı/yeni olma işareti, tur numarası ve hava/pist durumu. Yakıt ölçülmüyor; tur numarası yakıtın kesin ölçümü değildir.
Yasak girdiler: lap_time_s ve sektörler/zaman farkları gibi türevleri, sınıflandırma hedefi ve final sonuç bilgileri. İlk sürümde mevcut sıra da kullanılmaz.
Filtreler: pozitif ve mevcut süre; güvenilirlik alanlarına göre açık kurallar; pit giriş/çıkış turlarının ayrılması. accurate_lap=False yalnız bozuk veri demek değildir; filtre güvenlik aracı ve bazı özel koşulları da dışlayabilir. Son kapsam ve her filtreden sonra satır sayısı raporlanır. Sırf uzun diye tüm turlara keyfî süre kesmesi uygulanmaz. Özelliklerde eksikler yalnız eğitimden öğrenilen yöntemle doldurulur; hedefler doldurulmaz.
Modeller: Ridge ve RandomForestRegressor. Baseline: eğitim hedef ortalaması; ek kontrol: eğitim pist ortalaması (bilinmeyen pist için eğitim genel ortalaması). CV içinde baseline ortalamaları da yalnız ilgili eğitim katında hesaplanır.
Seçim ölçütü: RMSE. Çıktılar: eğitim/test MAE, MSE, RMSE, R²; pozitif sürelerde MAPE de hesaplanır ve yönergedeki tablo doldurulur. Gerçek–tahmin saçılım grafiği ve y=x çizgisi zorunlu grafik için hazırlanır.

### Kümeleme

Soru: Pilot–yarış gözlemleri lastik kullanımı bakımından hangi strateji profillerine ayrılıyor?
Gözlem: Bir pilotun bir yarışındaki lastik kullanım özeti. Bu kişilik/sürüş agresifliği veya en iyi strateji ölçümü değildir.
Girdi adayları: hamur türlerinde kullanılan tur oranları, stint sayısı, ortalama stint uzunluğu, stint başına yeni lastik oranı. Yeni lastik oranı tur başına hesaplanmaz. Eski sezonlarda ek lastik adları (ultrasoft vb.) vardır: bunlar körlemesine modern soft/medium/hard'a dönüştürülmez; kategoriler korunur veya gerekçeli ayrı dönem analizi yapılır.
Kümeleme için pit turları genel regresyon filtresiyle silinmez. Eksik lastik kaydı oranı, sürülen mesafe ve erken çekilme etkisi denetlenir. Final sıra ve tur süresi kümelerin girdisi veya k seçim ölçütü değildir. Kimlikler yalnız yorumlama için tutulur.
Yöntem: eğitim dönemi özetlerinde ölçekleme + K-Means; k=2…8 başlangıç aralığı. Dirsek/silhouette, küme büyüklükleri ve anlamlılık incelenir. Beş lastik oranını sırf toplamı 1 diye otomatik azaltma yok; oran bloğunun ağırlığı ve stint özelliklerinin tekrarı kontrol edilir. Gerekirse daha sade özellik seçimi yapılır ve raporlanır. İsimler sonuçtan sonra verilir. Baseline/CV bu bölüm için yönergede beklenmiyor.

## Ortak deney tasarımı

2025 test olarak saklanır. Aynı yarışın turları/gözlemleri iki tarafa bölünmez. Görevlerin farklı filtrelerinden dolayı satır sayıları farklı olabilir; yarış/sezon bölme listeleri ortaktır.

Eski veri yararlı mı sorusu eğitim geliştirme döneminde iki katla ölçülür:

| Kat | Uzun geçmiş eğitim | Yakın geçmiş eğitim | Doğrulama |
|---|---|---|---|
| 1 | 2018–2022 | 2022 | 2023 |
| 2 | 2018–2023 | 2022–2023 | 2024 |

Bu iki katın ortalama ve kat bazlı sonuçları karşılaştırılır. Dönem kapsamı/ayarlar yalnız bu sonuçlardan seçilir. Sonra seçilen yaklaşım 2024 dahil geliştirme verisinde eğitilir; 2025 testi nihai değerlendirmede kullanılır. Zaman katları küçükse bunu gizlemek yerine belirsizlik olarak raporlarız. 2026'yı eklemek zorunlu değildir.

Yönerge dengesiz sınıflarda stratified bölme istiyor. Gelecek sezon testiyle birebir sınıf oranı eşitlemek aynı anda garanti edilemez. Zaman ve yarış bütünlüğüne öncelik verilmesi açıkça gerekçelendirilir; sınıf kapsamı eğitim/doğrulamada kontrol edilir, final değerlendirmede test dağılımı raporlanır. Bunun yönergenin birebir stratified uygulaması olmadığı saklanmaz. Hoca yöntem uyarlamasını kabul etmiyorsa alternatif bölme protokolü test sonuçları görülmeden belirlenir; test görüldükten sonra değiştirilmez.

Imputer, kategori kodlama ve ölçekleme Pipeline içinde her katın yalnız eğitim kısmından öğrenilir. Görülmemiş kategori yönetilir. track_status sürekli sayı olarak kullanılmaz; çoklu durum göstergeleri olarak ayrılır. Öğrenilmiş aykırı değer eşikleri varsa yalnız eğitimden hesaplanır. Kaynak sürümleri, random_state, paket sürümleri, seçilen özellikler, filtreler ve bölme listeleri kayıt altına alınır.

## Tarihli iş planı

| Tarih | Çalışma | Bitiş ölçütü |
|---|---|---|
| 15–18 Kasım | Gözlem/hedef tanımlarını ve yasak girdileri sabitle; 2018–2021 sonuçlarını eşleştir; eski lastik adlarını ve veri sözlüğünü tamamla. | Üç görev tanımı, özellik izin listeleri, genişletilmiş eşleşme sayıları. |
| 19–22 Kasım | Göreve özgü temizlik ve veri kalite raporu; anormal pitler, eksik hedefler, hava zamanları, çekilmeler; yarış bazlı bölme dosyaları. | Tek komutla görev tabloları; satır kaybı dökümü; sızıntı kontrolleri. |
| 23–27 Kasım | Sınıflandırma baseline, RF, ANN; sınırlı mimari/ayar denemesi; zaman CV; uzun/yakın geçmiş karşılaştırması. | Test açılmadan CV ve eğitim tabloları, ANN karşılaştırması. |
| 28 Kasım–2 Aralık | Regresyon baseline'ları ve iki model; aynı dönem protokolü; hata analizi. | CV ve eğitim MAE/MSE/RMSE/R²/MAPE; eğitim/doğrulama grafikleri. |
| 3–5 Aralık | Pilot–yarış lastik özetleri, ölçekleme, K-Means ve k gerekçesi; küme yorumları. | Küme sayısı grafiği, büyüklükler, profil tablosu. |
| 6–8 Aralık | Ayarları sabitle; nihai 2025 testi; bütün zorunlu tablolar/grafikler; baştan çalıştırma kontrolü. | Sonuç dosyaları ve yeniden çalışan Colab/notebook. 8 Aralık'tan sonra yeni özellik/algoritma yok. |
| 9–14 Aralık | Raporun nihai el yazısı, bölümler halinde günlük çalışma; tablolar ve grafikler. | Bütün sayfalar yazılmış, numaralı ve okunaklı. |
| 15–16 Aralık | CamScanner tarama, tek PDF, sıra/netlik/ad kontrolü; GitHub ve Colab son erişim kontrolü. | Açılıp okunabilen teslim PDF'si ve erişilebilir kod bağlantısı. |
| 17–18 Aralık | 3–5 dakikalık savunma provası; Teams yüklemesi, yüklenen dosyayı tekrar açma; asıl kâğıt teslimi. | Dijital teslim doğrulanmış, fiziksel teslim gerçekleştirilmiş veya hocanın ilan ettiği teslim usulü/tarihi netleştirilmiş. |
| 19–20 Aralık | Beklenmedik tarama, erişim ve teslim sorunları için tampon. | 20 Aralık 23:59'dan önce tamamlanmış teslim. |

Planlanan kişisel çalışma: normal günlerde yaklaşık 60–90 dakika, bazı hafta sonu oturumlarında 2–3 saat. Model çalışma süreleri bekleme süresidir; öğrenme ve sonuç yorumlama zamanı ayrıca gerekir. El yazısı haftasında günde 60–90 dakika ayrılır. Bunlar çalışma tahminidir, yönerge şartı değildir.

## El yazısını sona bırakmama yöntemi

22 Kasım'a kadar veri sözlüğünü ve kendi problem tanımını kısa çalışma notlarıyla yaz. Her deney bittiğinde şu beş soruyu kendi cümlelerinle cevapla: neyi tahmin ettim, hangi girdilerle, neyi neden dışladım, baseline neydi, sonuç ne söylüyor?
6–8 Aralık'ta sayıları sabitle. Nihai sayıları görmeden metrik tablolarını temiz rapor kâğıdına geçirme. 9–14 Aralık'ta temize çek. Kapak ve veri/görev açıklamalarını daha erken taslaklaştırmak mümkündür.

Yönergede sayfa sınırı yok. Planlama tahmini: kapak 1; veri tanıma 2–3; deney tasarımı 1–2; sınıflandırma 2–3; regresyon 2–3; kümeleme 1–2; sonuç/kaynaklar/GitHub 1–2 sayfa. Yaklaşık 10–16 sayfa, yazı büyüklüğüne ve tablolara bağlıdır; hedefi şişirmek için kullanılmaz.

Görsel beklentisi: regresyon gerçek–tahmin grafiği açıkça zorunlu. Karmaşıklık matrisi sayısal tablo olarak da gösterilebilir. Küme sayısı için dirsek/silhouette gerekçesi gerekir; bunu küçük bir grafikle göstermek faydalıdır. Dekoratif F1 fotoğrafı istenmiyor. Basılı bilgisayar grafiğini el yazısı rapora yapıştırmaya izin verilip verilmediği açıklanmıyor; bunu öğrenmeden izin varmış gibi davranma. İzin yoksa gerçek çıktıyı referans alarak eksenli ve ölçekli, temsilî noktaları nasıl seçtiği belirtilmiş el çizimi hazırlanır; sayılar uydurulmaz. 15 Kasım'dan itibaren bu sunum tercihini netleştirmek yeniden yazmayı önler.

## Yönerge karşılıkları

- En az 1000 gözlem/8 özellik; sayısal ve kategorik alanlar; kaynak/lisans: veri tanıma ve nihai girdi listeleri. Ham 33 sütunun hepsi girdi sayılmaz.
- Sınıflandırma: gözlem/X/y, iki farklı algoritma ve ANN, ANN denemesi, yalnız eğitimde CV, baseline, accuracy ve macro P/R/F1, karmaşıklık matrisi, CV/eğitim/test/yorum tablosu.
- Regresyon: sürekli hedef, iki model, CV, baseline, eğitim/test MAE/MSE/RMSE/R² (bu projede MAPE de), gerçek–tahmin grafiği, CV ve metrik karşılaştırma tablosu.
- Kümeleme: hedef yok, ölçekleme, bir algoritma, k gerekçesi, alan yorumu. Baseline/CV şartı yok.
- Sızıntı: görev hedefleri/türevleri başka görevlerin X'inde yok; yarış ve zaman bölmesi; eğitimde öğrenilen ön işleme; örnek sızıntı senaryosu; seed ve tekrar üretim.
- Rapor: ilk sayfa öğrenci adı/numarası/tarih/veri kaynağı; veri tanıma; üç yöntem ve sonuçlar; sızıntı; kendi cümleleriyle sonuç; en sonda açık GitHub URL'si.
- Teslim: el yazısı, bütün sayfalarda sıralı numara, CamScanner ile tek PDF, Teams, ayrıca asıl kâğıtlar. Dosya adı OgrenciNo_Ad_Soyad_ML_F26.pdf; Türkçe karakter/boşluk yok.
- Kod: erişilebilir GitHub, açıklamalı ve sonuçları yeniden üreten kod, veri kaynakları ve çalıştırma adımları README; Colab tercihen. Kaynak commitlerine bağlı indirme ve sürüm bilgisi korunur. Yerel C: yollarına bağımlılık kaldırılır.
- Sözlü savunma: 3–5 dakika; öğrenci her adımı açıklayabilmeli.

## Takvim sıkışırsa

Önce isteğe bağlı karşılaştırmaları, geniş hiperparametre aramalarını, 2026 ek deneyi ve uygulama arayüzünü çıkar. Zorunlu iki sınıflandırıcı/ANN denemesi, iki regresyon modeli, CV, baseline, metrikler, kümeleme ve el yazısı için ayrılan süreyi kesme. Yeni uygulama, canlı kamera veya web paneli bu ödev kapsamının şartı değil.

Başarı ölçütü yüksek skor değil: doğru tanımlanmış problem, sızıntısız deney, baseline'a göre dürüst yorum ve yeniden üretilebilir sonuç. Test skoru zayıf çıkarsa testten öğrenerek modeli tekrar tekrar değiştirmek yerine sonucu ve sınırları tartış.
