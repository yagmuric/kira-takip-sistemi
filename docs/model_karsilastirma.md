# 🤖 Model Karşılaştırması

**Kod:** `ml/model_karsilastirma.py` (özellikler: `ml/ozellikler.py`, uyarı mantığı: `ml/uyari.py`)
**Sonuç tablosu:** `docs/model_sonuclari.csv` · **Grafikler:** `docs/figurler/10–12`
**Kaydedilen model:** `models/kira_modeli.joblib` (+ `kira_modeli_bilgi.json`)
**Yeniden üretmek için:** `python -m ml.model_karsilastirma`

> ⚠️ Sonuçlar **sentetik veri** üzerindedir. Bölüm 6'daki sınırlılıklar okunmadan genellenmemelidir.

---

## 1. Amaç ve Değerlendirme Yöntemi

Model, ilan özelliklerinden **adil kirayı** tahmin eder. Tahmin, ilan fiyatıyla karşılaştırılarak 🟢 / 🟡 / 🔴 uyarısı üretilir.

Burada önemli bir ayrım var. Model eğitimde **ilan fiyatını** (`kira`) görür, çünkü gerçek hayatta bilinen tek değer odur. Ama asıl amaç **adil kirayı** bulmaktır. Sentetik veride adil kira (`adil_kira`) bilindiği için model ona göre değerlendirildi.

| Metrik | Ne ölçer? |
|---|---|
| **MAPE (adil)** | Tahminin adil kiradan ortalama yüzde sapması. **Ana metrik.** |
| **Sistematik sapma** | Tahmin / adil kira oranının medyanı. Pozitifse model adil kirayı sürekli yüksek tahmin ediyor demektir. |
| **Kesinlik** | 🔴 verilen ilanların ne kadarı gerçekten fazla fiyatlı? |
| **Duyarlılık** | Gerçekten fazla fiyatlı ilanların ne kadarına 🔴 verildi? |
| **F1** | Kesinlik ve duyarlılığın dengeli ortalaması |
| **Sınıf doğruluğu** | Üç sınıfın (🟢🟡🔴) tamamının doğru verilme oranı |

**Veri bölme:** 4.000 ilanın %80'i eğitim (3.200), %20'si test (800) için ayrıldı. Bölme il bazında katmanlı yapıldı. Model seçimi eğitim kümesinde **5 katlı çapraz doğrulama (ÇD)** ile yapıldı. Test kümesine yalnızca en sonda, bir kez bakıldı.

## 2. Karşılaştırılan Yöntemler

| Yöntem | Açıklama |
|---|---|
| Naif taban | İlçe m² kirası × brüt m². Model değil; "makine öğrenmesi buna göre ne kazandırıyor?" sorusu için kıyas noktası. |
| Doğrusal regresyon (ham) | Hedef `kira`, özellikler olduğu gibi |
| Doğrusal regresyon (log) | Hedef `log(kira)`; log(m²), log(ilçe m² kirası) ve bina yaşı grupları |
| **Doğrusal regresyon (log, Huber)** | Aynı model, **Huber kaybıyla**. Büyük hatalara (fazla fiyatlı ilanlara) daha az ağırlık verir. |
| Random Forest | Hedef `log(kira)`, 400 ağaç |
| LightGBM | Hedef `log(kira)`, kare hata kaybı |
| LightGBM (medyan kaybı) | Hedef `log(kira)`, medyan (quantile 0,5) kaybı; dayanıklı |
| Gürültüsüz formül | Veri üreticinin kendi formülü; modelin göremeyeceği "gizli kalite" gürültüsü hariç her şeyi bilir. MAPE için **ulaşılabilecek alt sınırı** gösterir. |

**Ortak özellikler (`ml/ozellikler.py`):** ilçe referans m² kirası, oda numarası (1+0 → 1 … 4+1 → 5), bodrum / zemin / en üst kat bayrakları, evet-hayır özellikleri, il, ev tipi, ısıtma. Ağaç modellerinde ilçe ayrıca kategorik değişken olarak da girer.

**Hiperparametre ayarı:** LightGBM için eğitim kümesinde 5 katlı ÇD ile küçük bir ızgara tarandı (yaprak sayısı 7/15/31, yaprakta en az örnek 10/40, öğrenme oranı 0,02/0,05; iki kayıp fonksiyonu; toplam 24 ayar). En iyi ayar (7 yaprak, en az 40 örnek, öğrenme oranı 0,02, 2.000 ağaç) ÇD MAPE'sini **%8,26'dan %7,62'ye** indirdi. Sıralama değişmedi.

## 3. Sonuçlar

![Model karşılaştırması](figurler/10_model_karsilastirma.png)

### 5 katlı çapraz doğrulama (eğitim kümesi, ortalama ± std)

| Model | MAPE (adil) | Sistematik sapma | F1 |
|---|---|---|---|
| Naif taban | 15,62 ± 0,42 % | +4,4 % | 0,53 |
| Doğrusal (ham) | 17,47 ± 0,80 % | +5,9 % | 0,60 |
| Doğrusal (log) | 7,34 ± 0,29 % | +4,9 % | 0,85 |
| **Doğrusal (log, Huber)** | **6,35 ± 0,26 %** | **+2,8 %** | 0,83 |
| Random Forest | 11,08 ± 0,14 % | +4,7 % | 0,67 |
| LightGBM | 8,41 ± 0,29 % | +4,9 % | 0,80 |
| LightGBM (medyan) | 7,62 ± 0,21 % | +3,0 % | 0,79 |

### Test kümesi (800 ilan, eğitimde hiç kullanılmadı)

| Model | MAPE (adil) | MAE (TL) | Sapma | Kesinlik | Duyarlılık | F1 | Sınıf doğruluğu (🟢 ≤ %0) | Sınıf doğruluğu (🟢 ≤ %5) |
|---|---|---|---|---|---|---|---|---|
| Naif taban | 15,26 % | 6.245 | +2,9 % | 0,47 | 0,78 | 0,59 | 0,51 | 0,67 |
| Doğrusal (ham) | 17,81 % | 5.399 | +5,5 % | 0,46 | 0,72 | 0,56 | 0,51 | 0,69 |
| Doğrusal (log) | 7,36 % | 2.819 | +4,7 % | 0,85 | 0,84 | 0,84 | 0,64 | 0,85 |
| **Doğrusal (log, Huber)** | **6,44 %** | **2.521** | **+2,7 %** | 0,80 | 0,87 | 0,83 | 0,65 | **0,82** |
| Random Forest | 10,59 % | 3.813 | +4,6 % | 0,63 | 0,78 | 0,70 | 0,58 | 0,76 |
| LightGBM | 8,15 % | 3.051 | +4,8 % | 0,82 | 0,85 | 0,84 | 0,65 | 0,84 |
| LightGBM (medyan) | 7,50 % | 2.801 | +2,9 % | 0,73 | 0,87 | 0,80 | 0,65 | 0,79 |
| *Gürültüsüz formül* | *5,77 %* | *2.365* | *0,0 %* | *0,70* | *0,92* | *0,80* | *0,67* | *0,76* |

ÇD ve test sonuçları birbirine çok yakın. Modeller aşırı öğrenme (overfitting) göstermiyor.

**Seçilen model: Doğrusal regresyon (log, Huber).** ÇD'de ve testte en düşük MAPE'ye ve en düşük sistematik sapmaya sahip. Ulaşılabilecek alt sınıra (%5,8) yalnızca 0,7 puan uzak. Eğitimi 0,07 saniye sürüyor ve katsayıları doğrudan yorumlanabiliyor.

İl bazında (test): Çanakkale MAPE %6,19, F1 0,84 · İstanbul MAPE %6,60, F1 0,83. Model iki ilde dengeli çalışıyor.

![Tahmin ve adil kira](figurler/11_tahmin_ve_adil_kira.png)

Test ilanlarının **%79'unda** tahmin, adil kiranın ±%10'u içinde.

## 4. Bulgular ve Tartışma

### 4.1 Makine öğrenmesi naif yönteme göre ne kazandırıyor?
Yalnızca konum ve m²'ye bakan naif yöntem %15,3 hata yapıyor. Seçilen model bu hatayı **%6,4'e** indiriyor (%58 iyileşme). Kırmızı uyarının F1 değeri 0,59'dan 0,83'e çıkıyor. Yani evin diğer özelliklerini (yaş, kat, eşya, site vb.) hesaba katmak uyarının güvenilirliğini belirgin şekilde artırıyor.

### 4.2 Log dönüşümü şart
Hedefi doğrudan `kira` alan doğrusal model, naif yöntemden bile kötü (%17,8). Test ilanlarından 13'ü için negatif ya da 1.000 TL'nin altında kira tahmin etti. Kira, özelliklerin **çarpımıyla** oluşur (ör. eşyalı → ×1,15). Log alındığında bu çarpımlar toplama dönüşür ve doğrusal model uygun hale gelir. EDA'daki çarpıklık bulgusu (Bölüm 2) bu sonucu öngörmüştü.

### 4.3 Fazla fiyatlı ilanlar tahmini şişiriyor; dayanıklı kayıp düzeltiyor
EDA'da öngörüldüğü gibi, kare hata kaybıyla eğitilen bütün modeller adil kirayı **~%5 yüksek** tahmin ediyor. Sebep, eğitim verisindeki %20'lik fazla fiyatlı ilan grubu. Huber ve medyan kayıpları bu ilanların etkisini azaltarak sapmayı **%2,7–3,0'a** indirdi ve MAPE'yi 0,6–0,9 puan iyileştirdi. Sapma tamamen sıfırlanmıyor, çünkü fazla fiyatlı ilanlar %20 ile azınlıkta ama ihmal edilemeyecek kadar çoklar.

### 4.4 F1 tek başına yanıltıcı olabilir
Gürültüsüz formülün F1 değeri (0,80), sistematik sapması olan bazı modellerden **daha düşük** (ör. Doğrusal log: 0,84). Bunun sebebi sentetik verinin yapısı:
- Normal ilanlar adil kiranın ±%4 civarında, fazla fiyatlı ilanlar ise %15–45 üzerinde. Arada **%10–15'lik bir boşluk** var.
- Adil kirayı ~%5 yüksek tahmin eden bir model, kırmızı eşiğini fiilen %10'dan ~%15'e kaydırıyor. Bu da tesadüfen boşluğa denk geliyor ve yanlış alarmları azaltıyor.
- Gerçek ilanlarda böyle temiz bir boşluk beklenmez. Bu yüzden model seçiminde F1 yerine **MAPE ve sistematik sapma** esas alındı. Doğru tahmin, gerçek veride de doğru uyarı verir; tesadüfi sapma vermez.

### 4.5 Sarı / yeşil ayrımı zayıf
![Karışıklık matrisi](figurler/12_uyari_karisiklik_matrisi.png)

- 🔴 sınıfı iyi ayrılıyor: fazla fiyatlı ilanların **%87'si** yakalanıyor, yalnızca %1'i 🟢 olarak görünüyor.
- 🟡 sınıfındaki ilanların **%51'i 🟢** olarak sınıflanıyor. Sebep: 🟢/🟡 sınırı %0'da, modelin tipik hatası ise ~%6. Fiyatı adil kiranın %0–5 üzerinde olan bir ilanı, modelin hata payı içinde "uygun"dan ayırmak mümkün değil. Modelin yukarı yönlü %2,7 sapması da ilanları 🟢 tarafına itiyor.
**Karar (9 Aralık 2026): 🟢 için %5 tolerans bandı.** Yeni kural: fark ≤ %5 → 🟢, %5–10 → 🟡, > %10 → 🔴. Kırmızı eşiği değişmedi, bu yüzden kesinlik, duyarlılık ve F1 aynı kaldı. Seçilen modelde etkisi:

| | 🟢 ≤ %0 (eski) | 🟢 ≤ %5 (yeni) |
|---|---|---|
| Üç sınıfın doğru verilme oranı | %65 | **%82** |
| Uygun ilanların doğru sınıflanma oranı | %77 | **%86** |
| Uygun ilanlara yanlışlıkla 🔴 verilme oranı | %2 | %4 |
| İlanların 🟡 payı (gerçek) | %39 | %8 |

- Kullanıcı açısından kazanç: Adil fiyatlı ilanların çok büyük kısmı artık 🟢 görünüyor. Model, hata payının içinde kalan farklar için uyarı üretmiyor.
- 🟡 sınıfı küçüldü ve hâlâ zor ayrılıyor: bu ilanların yalnızca %19'u doğru sınıflanıyor (test kümesinde 48 ilan). %5–10 aralığı modelin ~%6'lık hata payıyla neredeyse aynı genişlikte olduğundan bu beklenen bir durum. 🟡 bu yüzden kesin bir yargı olarak değil, "pazarlık payı olabilir" anlamında sunulmalı.
- Sistematik sapması daha büyük modeller (Doğrusal log 0,85, LightGBM 0,84) bu ölçütte de Huber modelinden (0,82) biraz yüksek çıkıyor. Sebep F1'deki ile aynı (4.4): sentetik verideki boşluk sapmayı ödüllendiriyor. Model seçimi değişmedi.
- Ek öneri: Kullanıcıya modelin hata payını da göstermek (ör. "tahmini adil kira 28.000 TL ± 1.800 TL").

### 4.6 Ağaç modelleri neden geride kaldı?
EDA'da il × m² etkileşimi nedeniyle ağaç modellerinin öne geçmesi beklenmişti; bu hipotez sentetik veride **doğrulanmadı**. Sebebi veri üreticinin yapısı: fiyat, çarpanların çarpımıyla üretiliyor. Log alındığında ilişki tamamen doğrusal ve toplamsal hale geliyor. Etkileşim de `log(ilçe m² kirası) + log(m²)` toplamıyla doğrusal modele kendiliğinden giriyor. Yani doğrusal log modeli bu veri için **"doğru kurulmuş" (correctly specified)** bir model. Ağaçlar aynı yapıyı parçalı adımlarla yaklaşık olarak öğrenmek zorunda kalıyor.

## 5. Kararlar

| Karar | Gerekçe |
|---|---|
| 1. dönem modeli: **Doğrusal regresyon (log, Huber)** | En düşük MAPE ve sapma; hızlı; katsayıları yorumlanabilir |
| LightGBM (medyan) yedek aday olarak tutuluyor | Gerçek veride doğrusal olmayan ilişkiler varsa öne geçebilir |
| Model seçiminde ana ölçüt MAPE + sistematik sapma | F1, sentetik verideki boşluk nedeniyle yanıltıcı (4.4) |
| Uyarı mantığı tek modülde (`ml/uyari.py`) | Değerlendirme ve backend aynı kuralı kullanmalı. Testler bu modülde bir kayan nokta hatasını yakaladı: tam %10 fazla fiyatlı ilan 🔴 oluyordu, düzeltildi. |
| 🟢 için %5 tolerans bandı | %0 sınırı modelin ~%6'lık hata payının içinde kalıyordu; sınıf doğruluğu %65 → %82 (4.5) |

## 6. Sınırlılıklar

1. **Sentetik veri:** Veri, çarpımsal bir formülle üretildi. Doğrusal log modelinin başarısı kısmen bu yapıdan kaynaklanıyor. Gerçek veride ilişkiler daha karmaşık olabilir; ağaç modelleri yeniden değerlendirilmeli.
2. **Gizli etkenler:** Manzara, tadilat gibi ilanda yazmayan etkenler (~%7 gürültü) hiçbir modelin göremeyeceği bir hata tabanı oluşturuyor (%5,8).
3. **Etiketin kaynağı:** Fazla fiyatlı etiketi yalnızca sentetik veride var. Gerçek ilanlarda uyarı başarısını ölçmek için uzman görüşü veya kiralanma fiyatı gibi bir referans gerekecek.
4. **Küçük gerçek örneklem:** Planlanan 50–100 gerçek ilanla güven aralıkları geniş olacak. Gerçek veri sonuçları yön gösterici olarak sunulmalı.

## 7. Sonraki Adımlar

- SHAP ile açıklanabilirlik. Doğrusal log modelde katkılar katsayılardan doğrudan hesaplanabilir. SHAP değerleri veri üreticideki bilinen çarpanlarla karşılaştırılacak (EDA bölüm 5'teki karıştırıcı değişken sorusunun cevabı).
- Gerçek ilanlar toplanınca: aynı betikle değerlendirme (`--veri`) ve ağaç modellerinin yeniden karşılaştırılması.
- ~~🟢 tolerans bandı kararı (4.5)~~ → %5 olarak uygulandı.
