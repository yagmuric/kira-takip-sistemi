# 🔎 Keşifsel Veri Analizi (EDA)

**Veri:** `data/processed/sentetik_ilanlar.csv` — 4.000 sentetik ilan (Çanakkale 1.583, İstanbul 2.417)
**Kod:** `ml/kesifsel_analiz.py` → grafikler `docs/figurler/` klasöründe
**Yeniden üretmek için:** `python -m ml.kesifsel_analiz`

> ⚠️ Bu analiz **sentetik veri** üzerindedir. Özellik etkileri, veri üreticideki varsayımları yansıtır. Gerçek ilanlar toplanınca aynı betik `--veri` parametresiyle gerçek veriye de uygulanabilir.

---

## 1. Veri Kalitesi

| Kontrol | Sonuç |
|---|---|
| Eksik değer | 0 |
| Tekrarlanan `ilan_id` | 0 |
| Brüt m² aralığı | 25 – 250 m² (medyan 89) |
| Bina yaşı aralığı | 0 – 60 yıl (medyan 10) |
| Kira aralığı | 5.000 – 316.750 TL (medyan 36.250) |

Sentetik veri olduğu için temizlik gerekmedi. Gerçek veride eksik alan, yazım farkı ("Kombi" / "Kombi (Doğalgaz)") ve hatalı fiyat (ör. satılık ilanın kiralık girilmesi) kontrolleri eklenmelidir.

## 2. Kira Dağılımı

![Kira dağılımı](figurler/01_kira_dagilimi.png)

- Medyan kira **Çanakkale'de 25.000 TL**, **İstanbul'da 45.750 TL** (yaklaşık 1,8 kat).
- Dağılım **sağa çarpık** (çarpıklık 1,76): az sayıda çok pahalı ilan var. Kiranın logaritması alındığında çarpıklık −0,15'e iniyor.
- **Modele etkisi:** Doğrusal regresyonda hedef olarak `log(kira)` kullanmak daha uygun. Hata yüzdesel olarak değerlendirilmeli (MAPE), çünkü 5.000 TL'lik hata Çanakkale'de büyük, İstanbul'da küçüktür.

## 3. Konumun Etkisi (İlçe)

![Çanakkale ilçeleri](figurler/02_canakkale_ilce_m2_kira.png)

- Çanakkale'de m² kirası en yüksek ilçe **Gökçeada** (~423 TL/m²), ardından üniversitenin bulunduğu **Merkez** (~360 TL/m²) geliyor. En düşük ilçe **Çan** (~213 TL/m²). En pahalı ile en ucuz ilçe arasında **2 kat** fark var.
- İstanbul'da fark daha büyük: Silivri ~308 TL/m², Zeytinburnu ~893 TL/m² (**~2,9 kat**). Grafik: [03_istanbul_ilce_m2_kira.png](figurler/03_istanbul_ilce_m2_kira.png)
- İlan fiyatlarının ilçe medyanları Emlakjet referansının **ortalama %4 üzerinde**. Bu bir hata değil: adil kiralar referansla örtüşüyor (sapma medyanı %0,1–0,3). Aradaki fark, fiyatı bilerek yüksek tutulan ilanlardan geliyor.
- **Modele etkisi:** İlçe en güçlü özelliklerden biri. 47 kategorisi olduğu için one-hot kodlama yerine **ilçe referans m² kirası** sayısal bir özellik olarak eklenebilir; böylece model yeni ilçelere de genelleşebilir.

## 4. Büyüklük ve Oda Sayısı

![Oda sayısı](figurler/04_oda_sayisina_gore_kira.png)
![m² – kira](figurler/05_m2_kira_iliskisi.png)

- Kira, oda sayısıyla düzenli artıyor. Çanakkale'de 1+0 → 12.250 TL, 4+1 → 53.000 TL.
- Brüt m², kirayla **en güçlü ilişkiye sahip özellik** (Spearman ρ = 0,69).
- m² başına artış iki ilde çok farklı: Çanakkale'de **~263 TL/m²**, İstanbul'da **~464 TL/m²**. Yani m²'nin etkisi konuma bağlı (**etkileşim**).
- **Modele etkisi:** Doğrusal model bu etkileşimi kendiliğinden öğrenemez. Ağaç tabanlı modeller (Random Forest, LightGBM) avantajlı olmalı. Bu, model karşılaştırmasında test edilecek bir hipotez.

## 5. Özelliklerin Etkisi

![Özellik etkisi](figurler/06_ozellik_etkisi.png)

İlçenin etkisini ayıklamak için **göreli m² kira** kullanıldı: ilanın m² kirası / ilçenin referans m² kirası (1,00 = ilçe ortalaması).

| Özellik | Gözlenen etki (Çanakkale / İstanbul) | Veri üreticideki gerçek çarpan |
|---|---|---|
| Asansör | +12,2% / +15,3% | +5% |
| Otopark | +7,1% / +9,9% | +4% |
| Eşyalı | +18,2% / +16,1% | +15% |
| Site içi | +15,6% / +21,5% | +8% |
| Balkon | −1,6% / −1,3% | **+2%** |

**Önemli bulgu: tek değişkenli karşılaştırma yanıltıcı.** Gözlenen etkiler gerçek çarpanlardan büyük çıkıyor, balkonda ise yön bile ters. Bunun sebebi özelliklerin birbiriyle ilişkili olması (**karıştırıcı değişken**):

- Asansörlü evlerin %12'si, site içi evlerin %25'i **rezidans** (×1,25). Asansörlü binalar ayrıca ortalama 3 yıl daha yeni. Asansörün "etkisi" aslında kısmen rezidans ve yeni binanın etkisi.
- Balkonsuz evlerin %24'ü **1+0**. Küçük evlerin m² fiyatı daha yüksek olduğu için balkon fiyatı düşürüyormuş gibi görünüyor.
- Benzer şekilde eşyalı evler daha küçük (medyan 63 m², eşyasızlarda 98 m²). Bu yüzden eşyalı olmak toplam kirayla **negatif** ilişkili görünüyor (ρ = −0,21, Grafik 9), ama m² kirasını artırıyor.

> **Sonraki aşamada doğrulandı:** Çok değişkenli model, gerçek etkileri ortalama 0,44 puan hatayla buldu (asansör +%5,0, balkon +%2,5). Tek değişkenli karşılaştırmanın hatası 5,2 puandı. Ayrıntılar: [açıklanabilirlik, bölüm 4](aciklanabilirlik.md).

**Sonuç:** Özelliklerin gerçek katkısı ancak hepsini birlikte değerlendiren **çok değişkenli bir modelle** ölçülebilir. "Neden bu fiyat?" açıklamasında basit karşılaştırma yerine **SHAP** kullanma kararını bu bulgu destekliyor. Sentetik veride gerçek çarpanlar bilindiği için SHAP'ın bunları ne kadar doğru bulduğu ayrıca test edilebilir.

## 6. Bina Yaşı

![Bina yaşı](figurler/07_bina_yasina_gore_m2_kira.png)

- Bina yaşlandıkça m² kira düzenli düşüyor. 0–5 yaş binalar ilçe ortalamasının ~%15 üzerinde, 30 yaşın üstündekiler ~%16 altında.
- İlişki doğrusal değil, basamaklı. Ağaç modelleri bunu doğrudan yakalayabilir; doğrusal modelde yaş grupları kullanılabilir.

## 7. Özelliklerin Kira ile Korelasyonu

![Korelasyon](figurler/09_kira_korelasyonu.png)

Brüt m² (0,69) açık ara en güçlü özellik. Toplam kat (0,27) ve bulunduğu kat (0,18) da pozitif. Bunun bir nedeni yüksek binaların İstanbul'da ve rezidanslarda daha yaygın olması. Korelasyon iki ili birlikte ölçtüğü için konum etkisini içerir; tek başına nedensellik göstermez.

## 8. Fiyat Sapması ve Uyarı Sınıfları

![Fiyat sapması](figurler/08_fiyat_sapmasi.png)

| Sınıf | Koşul | İlan oranı |
|---|---|---|
| 🟢 Uygun | fark ≤ %5 | %72,6 |
| 🟡 Biraz yüksek | %5 < fark ≤ %10 | %7,8 |
| 🔴 Yüksek | fark > %10 | %19,6 (Çanakkale %18,7, İstanbul %20,1) |

> İlk tasarımda 🟢 sınırı %0'dı (dağılım: 🟢 %41,4, 🟡 %39,0). Model aşamasında %5 tolerans bandına geçildi; gerekçe için bkz. [model karşılaştırması](model_karsilastirma.md), bölüm 4.5.

- Dağılım **iki tepeli**. İlanların çoğu adil kiranın ±%10'u içinde, fazla fiyatlı ilanlar ise %15–45 arasında ayrı bir grup oluşturuyor.
- Fazla fiyatlı ilanlar azınlıkta (yaklaşık 1'e 4). Uyarı sistemi değerlendirilirken doğruluk (accuracy) yerine **kesinlik (precision)** ve **duyarlılık (recall)** raporlanmalı.

**Modelleme için kritik nokta:** Modelin hedefi ilan fiyatı (`kira`). Eğitim verisindeki fazla fiyatlı ilanlar tahminleri yukarı çeker: ortalama `kira / adil_kira` oranı **1,057**, medyanı ise **1,01**. Ortalamayı hedefleyen bir model adil kirayı ~%5 yüksek tahmin eder ve bazı fazla fiyatlı ilanları kaçırır. Önerilen çözümler:
1. Aykırı değerlere dayanıklı kayıp fonksiyonu: **Huber** veya **medyan (quantile 0,5) regresyonu**. LightGBM ikisini de destekler.
2. Değerlendirmede tahminleri `kira` ile değil, sentetik veride bilinen **`adil_kira`** ile karşılaştırmak.

## 9. Model Aşaması İçin Çıkarımlar (Özet)

1. Hedef olarak `log(kira)` denenecek; hata MAPE ile de raporlanacak.
2. İlçe referans m² kirası sayısal özellik olarak eklenecek.
3. İl × m² etkileşimi ve basamaklı yaş etkisi nedeniyle ağaç modellerinin daha başarılı olması bekleniyor (hipotez).
4. Özellik etkileri birbirine karıştığı için açıklamada SHAP kullanılacak ve SHAP sonuçları bilinen çarpanlarla karşılaştırılacak.
5. Fazla fiyatlı ilanların eğitimi bozmaması için Huber / medyan kaybı denenecek; uyarı başarısı precision / recall ile ölçülecek.
