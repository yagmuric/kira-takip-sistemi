# 🧠 Açıklanabilirlik: "Neden bu fiyat?"

**Kod:** `ml/aciklama.py` (açıklama modülü, backend de kullanacak) · `ml/shap_analizi.py` (analiz)
**Sonuç tablosu:** `docs/shap_etkiler.csv` · **Grafikler:** `docs/figurler/13–15`
**Yeniden üretmek için:** `python -m ml.shap_analizi`

---

## 1. Neden Açıklanabilirlik?

Kullanıcı yalnızca "bu ilan pahalı" uyarısını görürse sisteme güvenmesi zordur. Sistem, tahmini adil kiranın **hangi özelliklerden** oluştuğunu göstermelidir. Örneğin "eşyalı olduğu için +2.000 TL, bina eski olduğu için −2.000 TL". Ayrıca EDA'da tek değişkenli karşılaştırmaların yanıltıcı olduğu görülmüştü (asansör ve balkon örnekleri, [EDA bölüm 5](kesifsel_analiz.md)). Özelliklerin gerçek katkısını ölçmek için çok değişkenli bir açıklama yöntemi gerekiyordu.

## 2. Yöntem: SHAP

**SHAP (SHapley Additive exPlanations)**, oyun teorisindeki Shapley değerlerine dayanır. Bir tahmini, "ortalama ilanın tahmini" ile o ilanın tahmini arasındaki farkı özelliklere adil şekilde paylaştırarak açıklar. En önemli özelliği **toplamsallıktır**: katkıların toplamı tahmini tam olarak verir.

Seçilen model log(kira) üzerinde doğrusal olduğu için SHAP değerleri **kesin ve kapalı formda** hesaplanır:

```
φj      = βj · (xj − ortalama(xj))            (log uzayında)
tahmin  = baz × exp(Σ φj)
baz     = başlangıç noktasının tahmini (kullanıcı ekranında: aynı ilçedeki ortalama ilan; analizde: tüm ilanların ortalaması, 34.989 TL)
```

- Her katkı bir **çarpandır**. exp(φ) = 1,10 ise o özellik tahmini ortalama ilana göre %10 artırıyor demektir.
- TL karşılığı için katkılar büyükten küçüğe sırayla bazın üzerine çarpılır. Böylece TL katkılarının toplamı tam olarak (tahmin − baz) olur.
- Tek sıcak kodlanmış sütunlar tek bir grupta toplanır. Kullanıcı ev tipi için üç ayrı sütun yerine tek satır görür ("Ev tipi: Daire").

**Doğrulama:** Kendi hesabımız, SHAP kütüphanesinin `LinearExplainer` sonucuyla 10⁻⁸ hassasiyetle aynı. Katkıların toplamı modelin tahminini 10⁻¹⁰ hassasiyetle veriyor (`tests/test_aciklama.py`). Backend bu sayede ağır SHAP kütüphanesine bağımlı olmadan anında açıklama üretebilir. Yedek model LightGBM için SHAP kütüphanesinin `TreeExplainer` aracı kullanıldı.

> **Yorum notu:** SHAP katkıları "ortalama ilana" göredir. Örneğin eşyalı bir evde "Eşyalı +%9,9" görünür. Eşyalı olmanın tam etkisi ise ×1,15'tir. Fark şuradan gelir: ortalama ilanın da %37'si eşyalı olduğu için, ortalama ilan zaten kısmen "eşyalı" sayılır. Bu yüzden özelliklerin tam etkisini ölçmek için ayrıca **karşı-olgusal analiz** yapıldı (Bölüm 4).

## 3. Global Önem: Fiyatı En Çok Ne Belirliyor?

![SHAP önem](figurler/13_shap_ozellik_onemi.png)

| Özellik grubu | Huber modeli | LightGBM |
|---|---|---|
| Büyüklük (m²) | %40,2 | %33,3 |
| Konum (il + ilçe) | %32,1 | %33,6 |
| Eşya | %5,7 | %4,8 |
| Bina yaşı | %5,3 | %5,3 |
| Isıtma | %3,6 | %3,2 |
| Site | %3,3 | %3,2 |
| Ev tipi | %3,0 | %3,3 |
| Kat | %2,8 | %3,1 |
| Asansör | %2,3 | %2,1 |
| Otopark | %2,0 | %1,9 |
| Balkon | %0,7 | %0,5 |
| Oda sayısı | %0,3 | %5,1 |

*Değer: ilgili özelliğin tahmini ortalama yüzde kaç değiştirdiği (ortalama |SHAP|, exp(·)−1).*

- Kirayı belirleyen iki ana etken **büyüklük ve konum**. Diğer özellikler tek tek %0,5–6 arası etki ediyor.
- İki model, oda sayısı dışında aynı sıralamayı veriyor. Veri üreticide oda sayısının **doğrudan bir etkisi yok**; kira yalnızca m²'ye bağlı. Doğrusal model bunu doğru öğrenmiş (%0,3). LightGBM ise önemin bir kısmını m² ile güçlü ilişkili olan oda sayısına aktarmış (%5,1). Ağaç modellerinde birbiriyle ilişkili özellikler arasında önemin bölünmesi bilinen bir durumdur. Bu nedenle SHAP önemi nedensellik olarak okunmamalıdır.

## 4. Model Gerçek Etkileri Buluyor mu?

Sentetik verinin önemli bir avantajı var: her özelliğin **gerçek etkisi biliniyor** (veri üreticideki çarpanlar). Bu sayede açıklamaların doğruluğu doğrudan test edilebildi. Gerçek veride bu mümkün değildir.

**Karşı-olgusal etki:** Her ilanda yalnızca ilgili özellik değiştirilir, diğer her şey sabit tutulur. Örneğin bütün ilanlar önce asansörlü, sonra asansörsüz kabul edilir ve iki tahmin arasındaki oranın medyanı alınır.

![Öğrenilen ve gerçek etkiler](figurler/14_ogrenilen_ve_gercek_etkiler.png)

| Özellik | Karşılaştırma | Gerçek | EDA (tek değişkenli) | **Huber modeli** | LightGBM |
|---|---|---|---|---|---|
| Asansör | var / yok | +5,0 % | +13,0 % | **+5,0 %** | +4,5 % |
| Otopark | var / yok | +4,0 % | +8,7 % | **+4,1 %** | +3,8 % |
| Eşyalı | var / yok | +15,0 % | +16,4 % | **+14,3 %** | +13,0 % |
| Site içi | var / yok | +8,0 % | +19,6 % | **+8,0 %** | +7,9 % |
| Balkon | var / yok | +2,0 % | **−1,3 %** | **+2,5 %** | +1,8 % |
| Rezidans | / Daire | +25,0 % | +48,4 % | **+24,0 %** | +27,0 % |
| Müstakil Ev | / zemin kat daire | +1,1 % | −9,0 % | **+1,4 %** | +1,2 % |
| Merkezi ısıtma | / Kombi | +2,0 % | +7,1 % | **+2,6 %** | +2,4 % |
| Klima | / Kombi | −7,0 % | −7,4 % | **−6,8 %** | −5,7 % |
| Soba | / Kombi | −15,0 % | −17,5 % | **−16,0 %** | −14,5 % |
| Bina yaşı 0–5 | / 11–20 | +10,0 % | +13,9 % | **+9,0 %** | +9,6 % |
| Bina yaşı 6–10 | / 11–20 | +4,0 % | +6,0 % | **+4,1 %** | +5,0 % |
| Bina yaşı 21–30 | / 11–20 | −8,0 % | −9,2 % | **−7,7 %** | −7,0 % |
| Bina yaşı 30+ | / 11–20 | −15,0 % | −18,2 % | **−16,2 %** | −15,5 % |
| Bodrum kat | / 1. kat | −15,0 % | −16,8 % | **−14,6 %** | −12,8 % |
| Zemin kat | / 1. kat | −6,0 % | −11,3 % | **−5,6 %** | −4,5 % |
| En üst kat | / 1. kat | −3,0 % | −2,5 % | **−2,8 %** | −1,9 % |
| Brüt m² +%10 | oda sayısı sabit | +9,0 % | – | **+9,0 %** | +7,7 % |
| **Ortalama mutlak hata** | | | **5,20 puan** | **0,44 puan** | **0,90 puan** |

**Bulgular:**
1. **Model, gerçek etkileri ortalama 0,44 puan hatayla geri buluyor.** Tek değişkenli karşılaştırmanın hatası 5,20 puan; yani model **~12 kat daha isabetli**.
2. **EDA'daki çelişkiler çözüldü.** Asansörün "+%13" etkisi aslında +%5. Aradaki fark, asansörlü binaların daha çok rezidans ve yeni bina olmasından geliyordu. Balkon tek değişkenli analizde fiyatı düşürüyor gibi görünse de gerçekte +%2 artırıyor; model bunu doğru buluyor (+%2,5). Rezidansın etkisi ise iki kat abartılmıştı (+%48 yerine +%25).
3. **Müstakil ev örneği:** İlk analizde müstakil evin etkisi "−%5 olmalı, model +%1 buluyor" diye görünmüştü. İnceleyince veri üreticinin müstakil evleri hep zemin katta oluşturduğu ve onlara zemin kat indirimi uygulamadığı anlaşıldı. Doğru karşılaştırma "müstakil ev / zemin kattaki daire" (0,95 / 0,94 = +%1,1); model bunu öğrenmiş (+%1,4). Bu örnek, karşı-olgusal karşılaştırmanın **gerçekçi** kurulması gerektiğini gösteriyor.
4. LightGBM de etkileri iyi buluyor (0,90 puan) ama doğrusal modelden biraz daha az isabetli; özellikle küçük etkileri biraz küçümsüyor. Bu sonuç, veri çarpımsal formülle üretildiği için beklenen bir durum ([model karşılaştırması 4.6](model_karsilastirma.md)).

## 5. Örnek Açıklamalar (Kullanıcı Ekranı Taslağı)

Bu şelale grafikleri, uygulamadaki "Neden bu fiyat?" ekranının taslağıdır.

**Başlangıç noktası: "bu ilçedeki ortalama ilan"** (karar: 9 Aralık 2026). Kullanıcı açıklamayı kendi baktığı ilçeyle kıyaslayarak okur: "Merkez'deki ortalama ilan 27.800 TL; bu ev küçük olduğu için −7.550 TL…". Teknik olarak başlangıç, aynı ilçedeki ilanların SHAP ortalamasıdır. Modelde konum yalnızca il ve ilçenin referans m² kirasıyla temsil edildiği için ilçe içinde konumun katkısı tam olarak **sıfırdır** ve satır kendiliğinden kalkar. Toplamsallık korunur: başlangıç + katkılar = tahmin. Arka plan verisinde 20'den az ilanı olan ilçelerde yedek olarak "bu ilçede, ortalama özelliklere sahip bir ev" kullanılır. Analiz ve global önem (Bölüm 3–4) için "tüm ilanların ortalaması" başlangıcı kullanılmaya devam eder.

> İlk taslakta başlangıç "tüm ilanların ortalaması" (34.989 TL) idi. Bu durumda Çanakkale'deki her ilanda büyük bir "Konum: −%15" satırı çıkıyor ve kullanıcının asıl merak ettiği özellik katkılarını gölgeliyordu.

### Örnek 1: Çanakkale Merkez, 1+1, 55 m², eşyalı (fazla fiyatlı ilan)
![Örnek 1](figurler/15_ornek_aciklama_1.png)

- Başlangıç (Merkez, Çanakkale ortalama ilan): 27.796 TL
- Büyüklük (55 m²): −7.551 TL · Bina yaşı (29): −1.701 TL · Eşyalı: +1.649 TL · Site içinde: +1.130 TL · Asansörlü: +498 TL · Otoparklı: +427 TL · diğer 5 özellik: +144 TL
- **Tahmini adil kira: 22.392 TL** (gerçek adil kira 21.610 TL). İlan fiyatı 26.250 TL, fark **+%17,2 → 🔴 Yüksek**.
- Okuma: Ev, ilçe ortalamasından küçük ve eski olduğu için adil kirası ortalamanın altında. Eşya ve site bunu kısmen telafi ediyor, ama ilan fiyatı yine de adil değerin belirgin şekilde üzerinde.

### Örnek 2: İstanbul Üsküdar, 3+1, 118 m² (adil fiyatlı ilan)
![Örnek 2](figurler/15_ornek_aciklama_2.png)

- Başlangıç (Üsküdar, İstanbul ortalama ilan): 51.276 TL
- Büyüklük (118 m²): +16.176 TL · Bina yaşı (21): −5.865 TL · …
- **Tahmini adil kira: 59.229 TL** (gerçek adil kira 61.380 TL). İlan fiyatı 60.250 TL, fark **+%1,7 → 🟢 Uygun**.

**Arayüz için öneriler:**
- Katkılar TL ve yüzde olarak birlikte gösterilmeli; en büyük 5–6 katkı ayrı satırlarda, kalanlar "Diğer" satırında toplanmalı.
- Tahminin yanında modelin tipik hata payı da gösterilmeli (ör. "22.400 TL ± %6").

## 6. Sınırlılıklar

1. **Bağımsızlık varsayımı:** Doğrusal SHAP, özellikleri bağımsız varsayar. Asansör ile kat sayısı gibi ilişkili özelliklerde katkıların paylaşımı tartışmaya açıktır.
2. **Açıklama modelin mantığını gösterir, piyasanın değil.** Model yanlış bir şey öğrenmişse açıklama da yanlış olur. Sentetik veride bu durum gerçek çarpanlarla kontrol edilebildi; gerçek veride edilemeyecek.
3. **Gerçek veride doğrulama:** Gerçek ilanlarda "gerçek etki" bilinmez. Etkilerin makul olup olmadığı alan bilgisiyle (ör. emlakçı görüşü, literatür) değerlendirilmelidir.
