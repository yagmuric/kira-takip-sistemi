# 📝 Geliştirme Günlüğü

Her çalışma gününde yapılanlar, alınan kararlar ve test sonuçları. Rapor yazarken kaynak olarak kullanılır.

---

## Gün 1 — 9 Aralık 2026

### Yapılanlar
- Proje klasör yapısı oluşturuldu (`data/`, `ml/`, `backend/`, `frontend/`, `tests/`, `docs/`).
- README, veri sözlüğü ve bu günlük yazıldı.
- Çanakkale (9 ilçe) ve İstanbul (38 ilçe) için ilçe bazında ortalama m² kira verileri kaydedildi (Emlakjet, Kasım 2026).
- Gerçek verilerle ayarlanmış **sentetik veri üretici** yazıldı (`ml/veri_uretici.py`).
- Elle gerçek ilan toplamak için CSV şablonu hazırlandı.

### Alınan Kararlar
| Karar | Gerekçe |
|---|---|
| Backend: Python + FastAPI | ML kütüphaneleriyle aynı dil, hızlı geliştirme |
| Frontend: React PWA | Tek kodla hem web hem telefon; staj deneyimi |
| Veritabanı: SQLite | Kurulum gerektirmez, 1. dönem için yeterli |
| Pilot bölge: Çanakkale + İstanbul | Çanakkale yüksek kira sorunu; İstanbul farklı fiyat seviyesi sağlar. Mimari tüm Türkiye'ye genişletilebilir. |
| Sentetik + küçük gerçek örneklem | Çanakkale için hazır açık veri seti bulunamadı |
| 3 kademeli uyarı (🟢🟡🔴) | Tek eşik yerine kullanıcıya daha anlamlı bilgi |

### Testler
- `pytest` → **24/24 test geçti** (yapı, tekrarlanabilirlik, değer geçerliliği, fiyat mantığı, kalibrasyon).
- 4000 ilanlık sentetik veri üretildi: Çanakkale 1583, İstanbul 2417 ilan; fazla fiyatlı oranı %19.6.

### Karşılaşılan Sorun ve Çözümü
- **Sorun:** İlk üretimde tüm ilçelerin m² kirası referanstan sistematik olarak **~%12 yüksek** çıktı. Sebep: özellik çarpanlarının (eşyalı ×1.15, site ×1.08…) ortalaması 1'in üzerinde.
- **Çözüm:** Üretimden sonra medyan m² kirasını referansa eşitleyen bir **normalizasyon adımı** eklendi. Sapmayı yakalayan yeni bir test yazıldı (`test_ilce_m2_kiralari_referansa_yakin`).
- **Sonuç:** Çanakkale ilçelerinde sapma **±%3.2'nin altına** indi.

| İlçe | Referans (TL/m²) | Üretilen (TL/m²) | Sapma |
|---|---|---|---|
| Gökçeada | 418 | 419 | +0.1% |
| Merkez | 342 | 345 | +1.0% |
| Ayvacık | 303 | 298 | −1.6% |
| Eceabat | 283 | 274 | −3.2% |
| Gelibolu | 280 | 281 | +0.5% |
| Bayramiç | 249 | 249 | −0.2% |
| Lapseki | 240 | 243 | +1.2% |
| Biga | 217 | 217 | +0.1% |
| Çan | 205 | 203 | −1.1% |

Çanakkale'de oda sayısına göre medyan kira: 1+0 → 12.250 TL, 1+1 → 20.000 TL, 2+1 → 29.000 TL, 3+1 → 37.750 TL, 4+1 → 53.000 TL.

### Sonraki Adım (Gün 2)
- Keşifsel veri analizi (grafikler)
- Model karşılaştırma: Linear Regression / Random Forest / LightGBM
- SHAP ile açıklanabilirlik

---

## Gün 2 — 9 Aralık 2026

### Yapılanlar
- **Keşifsel veri analizi** betiği yazıldı (`ml/kesifsel_analiz.py`): 9 grafik (`docs/figurler/`) ve özet tablolar üretiyor.
- Bulgular ve modele etkileri `docs/kesifsel_analiz.md` dosyasına yazıldı.
- `matplotlib` bağımlılıklara eklendi.
- EDA yardımcı fonksiyonları için 6 yeni test yazıldı.

### Öne Çıkan Bulgular
- Medyan kira: Çanakkale 25.000 TL, İstanbul 45.750 TL. Dağılım sağa çarpık (1,76); `log(kira)` ile −0,15.
- En güçlü özellik brüt m² (ρ = 0,69). m² başına artış ile göre değişiyor (Çanakkale ~263, İstanbul ~464 TL/m²), yani etkileşim var.
- **Karıştırıcı değişken bulgusu:** Tek değişkenli karşılaştırmada asansörün etkisi +%12–15 çıktı (gerçek çarpan +%5), balkonun etkisi ise negatif çıktı (gerçek +%2). Sebep: asansörlü ve site içi evlerin bir kısmı rezidans; balkonsuz evlerin %24'ü 1+0. Bu bulgu SHAP kullanma kararını destekliyor.
- İlan fiyatı ortalama olarak adil kiranın %5,7 üzerinde (medyan %1). Fazla fiyatlı ilanlar, ortalamayı hedefleyen modelin tahminlerini şişirebilir.

### Alınan Kararlar
| Karar | Gerekçe |
|---|---|
| Hedef olarak `log(kira)` denenecek | Kira dağılımı sağa çarpık |
| İlçe referans m² kirası özellik olarak eklenecek | 47 ilçe için one-hot yerine tek sayısal özellik; yeni ilçelere genelleşir |
| Huber / medyan kaybı denenecek | Fazla fiyatlı ilanlar (%20) tahmini yukarı çekmesin |
| Uyarı başarısı precision / recall ile ölçülecek | Sınıflar dengesiz (yaklaşık 1'e 4) |

### Testler
- `pytest` → **30/30 test geçti** (24 veri üretici + 6 EDA).

### Karşılaşılan Sorun ve Çözümü
- **Sorun:** İlçe grafiklerinde ilan fiyatı medyanları Emlakjet referansının ~%4 üzerinde çıktı.
- **İnceleme:** Adil kiralar referansla örtüşüyor (sapma medyanı %0,1–0,3). Fark, bilerek fazla fiyatlandırılan %20'lik ilan grubundan geliyor; veri üreticide hata yok.

### Sonraki Adım
- Model karşılaştırma: Linear Regression / Random Forest / LightGBM
- SHAP ile açıklanabilirlik

---

## Gün 3 — 9 Aralık 2026

### Yapılanlar
- `scikit-learn` ve `lightgbm` kuruldu, bağımlılıklara eklendi.
- **Özellik modülü** (`ml/ozellikler.py`): ilçe referans m² kirası, oda numarası, kat bayrakları, log dönüşümleri. Eğitim, backend ve SHAP aynı fonksiyonu kullanacak.
- **Uyarı modülü** (`ml/uyari.py`): 🟢/🟡/🔴 kuralı tek yerde.
- **Model karşılaştırma** betiği (`ml/model_karsilastirma.py`): 7 yöntem + 1 kıyas; %80/%20 bölme, 5 katlı ÇD, test değerlendirmesi, 3 grafik (`docs/figurler/10–12`), sonuç tablosu (`docs/model_sonuclari.csv`).
- En iyi model tüm veriyle yeniden eğitilip `models/kira_modeli.joblib` olarak kaydedildi.
- LightGBM için 24 ayarlık hiperparametre taraması yapıldı (ÇD MAPE %8,26 → %7,62).
- Bulgular `docs/model_karsilastirma.md` dosyasına yazıldı.

### Sonuçlar (test kümesi, 800 ilan)
| Model | MAPE (adil) | Sapma | F1 |
|---|---|---|---|
| Naif taban | 15,26 % | +2,9 % | 0,59 |
| Doğrusal (log) | 7,36 % | +4,7 % | 0,84 |
| **Doğrusal (log, Huber)** | **6,44 %** | **+2,7 %** | 0,83 |
| LightGBM (medyan) | 7,50 % | +2,9 % | 0,80 |
| Random Forest | 10,59 % | +4,6 % | 0,70 |
| Gürültüsüz formül (alt sınır) | 5,77 % | 0 % | 0,80 |

### Alınan Kararlar
| Karar | Gerekçe |
|---|---|
| 1. dönem modeli: Doğrusal regresyon (log, Huber) | En düşük MAPE ve sapma; alt sınıra 0,7 puan uzak; hızlı ve yorumlanabilir |
| Seçim ölçütü MAPE + sapma, F1 değil | Sapmalı modeller, sentetik verideki %10–15 boşluğu sayesinde yapay olarak yüksek F1 alıyor |
| LightGBM (medyan) yedek aday | Gerçek veride doğrusal olmayan ilişkiler olabilir |

### Öne Çıkan Bulgular
- Makine öğrenmesi naif yönteme göre hatayı %58 azaltıyor (15,3 → 6,4).
- Log dönüşümü şart: ham doğrusal model 13 ilan için negatif veya < 1.000 TL kira tahmin etti.
- EDA'daki öngörü doğrulandı: fazla fiyatlı ilanlar tahmini ~%5 şişiriyor; Huber / medyan kaybı bunu ~%3'e indiriyor.
- Ağaç modellerinin öne geçeceği hipotezi doğrulanmadı. Sebep: veri çarpımsal formülle üretildiği için log-doğrusal model "doğru kurulmuş" model.
- 🔴 sınıfı iyi ayrılıyor (%87 yakalama). 🟡 ilanların ise %51'i 🟢 görünüyor, çünkü %0 eşiği modelin ~%6'lık hata payının içinde kalıyor.

### Testler
- `pytest` → **42/42 test geçti** (24 veri üretici + 6 EDA + 12 model/özellik).

### Karşılaşılan Sorun ve Çözümü
- **Sorun 1:** Test, tam %10 fazla fiyatlı bir ilanın 🔴 sınıflandığını yakaladı (110/100 − 1 = 0,10000000000000009). Kural "fark > %10" olduğu için 🟡 olmalıydı.
  **Çözüm:** Uyarı mantığı `ml/uyari.py`'ye taşındı ve fark eşik karşılaştırmasından önce 6 ondalığa yuvarlanıyor.
- **Sorun 2:** İlk denemede "teorik üst sınır" adlı kıyas yönteminin F1 değeri gerçek modellerden düşük çıktı.
  **İnceleme:** Bu kıyas MAPE için bir alt sınır, F1 için değil (bkz. bulgu 4.4). Adı "Gürültüsüz formül (kıyas)" olarak düzeltildi.

### Bekleyen Karar
- 🟢 için tolerans bandı (ör. fark ≤ +%5 → 🟢) eklenip eklenmeyeceği.

### Sonraki Adım
- SHAP ile açıklanabilirlik ve bilinen çarpanlarla karşılaştırma.

---

## Gün 4 — 9 Aralık 2026

### Yapılanlar
- **🟢 tolerans bandı (%5)** uygulandı (Gün 3'te bekleyen karar). Yeni kural: fark ≤ %5 → 🟢, %5–10 → 🟡, > %10 → 🔴. `ml/config.py`, `ml/uyari.py`, README, testler, EDA ve model dokümanları güncellendi.
- `shap` kuruldu, bağımlılıklara eklendi.
- **Açıklama modülü** (`ml/aciklama.py`): log-doğrusal model için kesin, kapalı formda SHAP hesabı; özellik gruplama; TL / yüzde katkılar; okunur değer metinleri ("Zemin kat (2 katlı bina)"). Backend de bu modülü kullanacak.
- **SHAP analizi** (`ml/shap_analizi.py`): global önem (Huber + LightGBM TreeExplainer), öğrenilen etkilerin bilinen çarpanlarla karşı-olgusal karşılaştırması, iki örnek şelale açıklaması → `docs/figurler/13–15`, `docs/shap_etkiler.csv`.
- Bulgular `docs/aciklanabilirlik.md` dosyasına yazıldı. EDA dokümanına doğrulama notu eklendi.
- Açıklama modülü için 14 yeni test yazıldı.

### Tolerans Bandının Etkisi (seçilen model, test kümesi)
| | 🟢 ≤ %0 | 🟢 ≤ %5 |
|---|---|---|
| Üç sınıfın doğruluğu | %65 | %82 |
| Uygun ilanların doğru sınıflanması | %77 | %86 |
| Uygun ilana yanlışlıkla 🔴 | %2 | %4 |

### Öne Çıkan Bulgular
- Fiyatı en çok belirleyen etkenler **büyüklük (%40)** ve **konum (%32)**. Diğer özellikler tek tek %0,5–6 arası.
- **Model, gerçek çarpanları ortalama 0,44 puan hatayla buluyor.** EDA'daki tek değişkenli karşılaştırmanın hatası 5,20 puandı (~12 kat daha isabetli). LightGBM: 0,90 puan.
- EDA'daki çelişkiler çözüldü: asansör +%13 değil +%5; balkon negatif değil +%2; rezidans +%48 değil +%25.
- LightGBM önemin bir kısmını oda sayısına aktarıyor (%5,1). Veri üreticide oda sayısının doğrudan etkisi yok; doğrusal model bunu doğru öğrenmiş (%0,3). İlişkili özelliklerde önem bölünmesi örneği.

### Testler
- `pytest` → **56/56 test geçti** (24 veri üretici + 6 EDA + 12 model/özellik + 14 açıklama). Testler, kendi SHAP hesabımızın SHAP kütüphanesiyle 10⁻⁸ hassasiyetle aynı olduğunu da doğruluyor.

### Karşılaşılan Sorun ve Çözümü
- **Sorun 1:** İlk analizde müstakil evin öğrenilen etkisi +%1, gerçek çarpanı −%5 çıktı (6 puan hata).
  **İnceleme:** Veri üretici müstakil evleri hep zemin katta oluşturuyor ama onlara zemin kat indirimi uygulamıyor. Model bunu doğru öğrenmiş; hatalı olan, apartman dairesini katını değiştirmeden "müstakil" yapan karşılaştırma tanımıydı.
  **Çözüm:** Karşılaştırma "müstakil ev / zemin kattaki daire" olarak düzeltildi (gerçek 0,95 / 0,94 = +%1,1; model +%1,4).
- **Sorun 2:** SHAP kütüphanesiyle karşılaştırmada küçük bir fark (0,015) çıktı.
  **Sebep:** Kütüphane arka plan verisinden varsayılan olarak 100 örnek alt örnekliyor. Tüm arka plan kullanılınca fark 10⁻⁸'e indi.

### Sonraki Adım
- FastAPI backend: ilan listeleme / filtreleme, tahmin, uyarı ve açıklama uç noktaları.
- Açık arayüz kararı: açıklamada başlangıç noktası "ortalama ilan" mı, "bu ilçedeki ortalama ev" mi olsun?

---

## Gün 5 — 9 Aralık 2026

### Yapılanlar
- **Açıklama başlangıcı "ilçe ortalaması"** olarak değiştirildi (kullanıcı kararı). `Aciklayici.acikla(ilan, baz="ilce")`: başlangıç, aynı ilçedeki ilanların ortalaması. Konumun katkısı ilçe içinde tam olarak sıfır olduğu için satır kalkıyor. 20'den az ilanı olan ilçelerde yedek tanım: "bu ilçede ortalama özellikli ev". Analiz için `baz="genel"` korunuyor. Örnek grafikler ve `docs/aciklanabilirlik.md` güncellendi.
- **FastAPI backend** (`backend/`): `ayarlar.py`, `servis.py` (model + açıklama), `veritabani.py` (SQLite, filtreli sorgu), `semalar.py` (Pydantic doğrulama), `main.py` (uç noktalar).
- Uç noktalar: `/saglik`, `/secenekler`, `/ilanlar` (17 filtre, 7 sıralama, sayfalama), `/ilanlar/{id}` (detay + açıklama), `/tahmin`.
- `ml/uyari.py`'ye API kodları (`uygun` / `biraz_yuksek` / `yuksek`) ve kullanıcı mesajları eklendi.
- `fastapi`, `uvicorn`, `httpx` kuruldu; `data/kira.db` `.gitignore`'a eklendi.
- Dokümantasyon: `docs/backend_api.md`.

### Alınan Kararlar
| Karar | Gerekçe |
|---|---|
| Backend, `ml/` modüllerini doğrudan kullanıyor | Canlı sistem = değerlendirilen sistem; özellik / uyarı / açıklama kodu tek yerde |
| Tahmin, fark ve uyarı veritabanına önceden yazılıyor; model sürümü değişince yenileniyor | Uyarıya göre filtreleme ve sıralama SQL ile hızlı |
| `adil_kira` ve `fazla_fiyatli` veritabanına alınmıyor | Değerlendirme verisi kullanıcıya sızmamalı |
| Tahmin aralığı = ± test MAPE'si (%6,4) | Belirsizliği basitçe göstermek |
| Açıklama başlangıcı ilçe ortalaması | Kullanıcı ilanı kendi baktığı bölgeyle kıyaslıyor; büyük "konum" satırı diğer katkıları gölgelemiyor |

### Testler
- `pytest` → **90/90 test geçti** (24 veri üretici + 6 EDA + 12 model + 18 açıklama + 30 backend).
- Sunucu gerçek olarak (`uvicorn`) başlatıldı; `/saglik`, `/ilanlar`, `/docs` ve CORS ön kontrolü dışarıdan istekle denendi.

### Karşılaşılan Sorun ve Çözümü
- **Sorun 1:** İlk çalıştırmada bütün uç noktalar "servis / baglanti parametresi eksik" hatası verdi.
  **Sebep:** `from __future__ import annotations` tip ipuçlarını metne çeviriyor; FastAPI, fonksiyon içinde tanımlanan bağımlılık takma adlarını çözemiyordu. **Çözüm:** Bu satır `backend/main.py`'den kaldırıldı (Python 3.12'de gerekmiyor).
- **Sorun 2:** Tahminler 50 TL'ye yuvarlanınca sınıra yakın ilanlarda görünen sayılar etiketle çelişti (ekranda %9,96 fark, etikette "Yüksek"; gerçek fark %10,1).
  **Çözüm:** Gösterim 10 TL'ye yuvarlanıyor; uyarı her zaman yuvarlanmamış tahminden hesaplanıyor.
- **Sorun 3:** İlçe başlangıcı testi, 1.200 ilanlık test verisinde yedek tanıma düşen bir ilçe seçtiği için başarısız oldu. **Çözüm:** Test, en kalabalık ilçeyi seçecek şekilde düzeltildi; yedek tanım için ayrı bir test yazıldı.

### Sonraki Adım
- React PWA: filtre ekranı, ilan kartları (🟢/🟡/🔴 rozetleri), ilan detayı ve "Neden bu fiyat?" şelalesi.

---

## Gün 6 — 9 Aralık 2026

### Yapılanlar
- **React PWA arayüzü** (`frontend/`, adı "Adil Kira"): React 19 + Vite 8 + Tailwind 4 + React Router 7 + vite-plugin-pwa.
- Üç ekran:
  - **İlan listesi:** filtre paneli (masaüstünde sol sütun, telefonda alttan açılan çekmece), 7 sıralama, ilan kartları (🟢/🟡/🔴 rozeti, ilan fiyatı ve adil kira tahmini), sayfalama.
  - **İlan detayı:** fiyat özeti, olası aralık (± %6,4), uyarı kutusu, **"Neden bu fiyat?" şelale grafiği** (ilçe ortalamasından başlar, ilan fiyatı kesikli çizgiyle gösterilir), özellik tablosu.
  - **Fiyat kontrol:** başka bir sitede görülen ilanın bilgileri girilir; tahmin, uyarı ve açıklama gösterilir.
- PWA: manifest, simgeler (192 / 512 / maskable / apple-touch), service worker (uygulama kabuğu önbellekte, API "önce ağ").
- Vitest ile 17 arayüz testi.
- Arayüz ekran görüntüleri: `docs/figurler/16–18`.
- Dokümantasyon: `docs/frontend.md`; README'ye çalıştırma adımı 9 eklendi.

### Alınan Kararlar
| Karar | Gerekçe |
|---|---|
| Filtreler URL'de, parametre adları API ile aynı | Paylaşılabilir arama bağlantısı; geri tuşu ve yenileme filtreleri korur; sorgu API'ye dönüştürülmeden iletilir |
| Uyarı rozeti renk + simge + metin | Renk körü kullanıcılar için erişilebilirlik |
| Şelalede ilk 5 katkı ayrı, kalanı "Diğer" | Okunabilirlik; toplam yine tutuyor |
| Grafik kütüphanesi yok, şelale HTML/CSS ile çizildi | Paket küçük kaldı (gzip 91 kB); telefonda hızlı |
| Tahminin yanında olası aralık | Kullanıcı tahmini kesin bir sayı sanmasın |
| `npm audit` uyarıları (4 orta seviye) düzeltilmedi | Hepsi derleme aracındaki bağımlılıklarda (tarayıcıya gitmiyor); önerilen düzeltme eklentiyi geriye uyumsuz eski sürüme düşürüyor |

### Testler
- `npm test` → **17/17 test geçti** (biçimlendirme, rozet, URL filtre mantığı, şelale adımları, form dönüşümü, 3 bileşen çizimi).
- `pytest` → 90/90 test (değişiklik yok).
- Uçtan uca: derlenmiş uygulama gerçek API ile çalıştırıldı. Edge'in başsız (headless) modunda 1400 px ve 500 px genişlikte ekran görüntüleri alınıp incelendi. Fiyat kontrol formu vekil üzerinden `/tahmin`'e ulaşıyor.

### Karşılaşılan Sorun ve Çözümü
- **Sorun 1:** Görsel kontrolde kartlar ızgara sütununu doldurmuyordu, rozette "−%0" görünüyordu, dar ekranda üst menü taşıyordu. **Çözüm:**
  - kart bağlantısına `w-full` eklendi;
  - fark önce yuvarlanıp sonra işaretleniyor (`farkMetni`);
  - menü metni dar ekranda kısaltılıyor.
- **Sorun 2:** Düzeltmelerden sonra da ekran görüntüleri eski görünüyordu. **Sebep:** PWA service worker'ı eski sürümü önbellekten sunuyordu (tarayıcı profili yeniden kullanılmıştı). **Çözüm:** Temiz profille test edildi. Bu durum PWA'nın önbelleği gerçekten kullandığını da doğruladı. `registerType: "autoUpdate"` sayesinde kullanıcılar yeni sürümü bir sonraki açılışta alır.
- **Sorun 3:** `vite preview` yalnızca IPv6'da dinlediği için `127.0.0.1:4173` adresi açılmadı. **Çözüm:** `localhost` kullanıldı.

### Sonraki Adım
- 1. dönem raporu (malzeme: `docs/` altındaki tüm dosyalar ve figürler).
- Kullanıcı: Çanakkale'den 50–100 gerçek ilan toplama ve modelin gerçek veride sınanması.

### Ek — 1. dönem raporu taslağı (9 Aralık 2026)
- 1. dönem raporunun taslağı hazırlandı (okul şablonu yok).
- Bölümler: Özet, Giriş, İlgili çalışmalar, Veri, Keşifsel analiz, Model, Fiyat uyarısı, Açıklanabilirlik, Sistem, Test, Tartışma, Sonuç ve 2. dönem planı, Kaynaklar.
- Rapor yazılırken iki olgu düzeltildi: Çanakkale referans verisinde 9 ilçe var; %5 tolerans bandıyla fazla fiyatlı ilanların %4'ü (167'den 7'si) "Uygun" görünüyor.

### Ek — Jüri sunumu (9 Aralık 2026)
- 15 slaytlık jüri sunumu hazırlandı: problem, çözüm, uyarı mantığı, mimari, veri, keşifsel analiz, model karşılaştırması, seçilen model, açıklanabilirlik, arayüz, testler, sınırlılıklar, 2. dönem planı.
- Her slaytta konuşmacı notu var. Arayüz slaytından canlı demoya geçilmesi planlandı.
- Eksik: öğrenci/danışman bilgileri ve gerçek ilan sonuçları (toplama tamamlanınca eklenecek).

### Ek — Gerçek ilan dönüştürücü (12 Aralık 2026)
- `ml/ilan_ayristir.py`: ilan sayfasından kopyalanan metni gerçek ilan şablonuna çeviriyor. İlanlar elle bakılarak toplanıyor; otomatik veri çekme kullanılmıyor (sitelerin kullanım koşulları).
- Çeviri kuralları: bina yaşı aralığının ortası ("21-25 arası" → 23), giriş/bahçe katı → 0, bodrum/kot → -1, "Merkezi (Pay Ölçer)" → Merkezi. Referans listede olmayan ilçeler (Ezine, Yenice, Bozcaada) reddediliyor.
- Satıcı adı/telefon CSV'ye yazılmıyor; ham metin dosyası `.gitignore`'da.
- 21 yeni test; toplam 111 pytest + 17 Vitest = 128 test.
- Kullanıcı ilk 5 gerçek ilanı (sahibinden, 5–9 Aralık 2026; 4 Merkez, 1 Lapseki) girdi; 5'i de dönüştürüldü. Fiyatın ilan başlığının sonunda geçtiği biçim için dönüştürücü düzeltildi (+1 test).
- İlk bakış (5 ilan, sonuç çıkarmak için çok az): ilan − tahmin farkı −%30 ile +%33 arasında; Merkez'deki 4 ilanın 3'ünde model ilandan yüksek tahmin etti.
- 12 gerçek ilan (Merkez 4, Lapseki 6, Biga 2). "0 (oturuma hazır)" bina yaşı biçimi eklendi (+1 test). İlan fiyatı ile model tahmini arasındaki mutlak fark: ortalama %29, medyan ~%21 (sentetik test kümesindeki %6,44 ile doğrudan karşılaştırılamaz; gerçek ilanlarda "adil kira" bilinmiyor). 5/12 ilan Yüksek uyarısı aldı. Lapseki 1+0 35 m² eşyalı 20.000 TL ilanı (+%130) kontrol edilecek.
- 12 gerçek ilan (Merkez 4, Lapseki 6, Biga 2). "0 (oturuma hazır)" bina yaşı biçimi eklendi (+1 test). İlan fiyatı ile model tahmini arasındaki mutlak fark: ortalama %29, medyan ~%21 (sentetik test kümesindeki %6,44 ile doğrudan karşılaştırılamaz; gerçek ilanlarda "adil kira" bilinmiyor). 5/12 ilan Yüksek uyarısı aldı. Lapseki 1+0 35 m² eşyalı 20.000 TL ilanı (+%130) kontrol edilecek.
- 24 gerçek ilan (Merkez 8, Biga 6, Lapseki 5, Gelibolu 4, Çan 1). Buçuklu oda ("1.5+1") bir alt sınıfa yuvarlanıyor (+5 test; dönüştürücü testleri 28). Mutlak fark: ortalama %19,3, medyan %12,9. Gelibolu ve Biga'da tahminler çoğunlukla ±%7 içinde; Merkez'de model ilanlardan yüksek tahmin etmeye devam ediyor (8 ilanın 7'si).
- 31 gerçek ilan, 30 hedefi geçildi (Merkez 14, Biga 6, Lapseki 5, Gelibolu 4, Çan 2). Mutlak fark ortalama %17,8, medyan %12,4. İlçe bazında medyan fark (ilan − tahmin): Merkez −%8, Biga %0, Gelibolu +%2, Lapseki +%17, Çan +%26. Yorum: referans m² kiralarındaki ilçe farkı gerçek ilanlarda daha dar; model Merkez'i pahalı, Çan ve Lapseki'yi ucuz görüyor.

### Ek — Gerçek ilanlarda ilk değerlendirme (12 Aralık 2026)
- `ml/gercek_degerlendirme.py`: modeli 31 gerçek ilanda değerlendiriyor; naif tabanla kıyaslıyor; `docs/gercek_ilan_sonuclari.csv`, `docs/gercek_ilce_ozeti.csv`, figür 19 (ilan fiyatı ve tahmin) ve 20 (ilçelere göre fark) üretiyor. Bulgular `docs/gercek_degerlendirme.md`'de.
- Sonuç: ortalama fark %15,9, medyan %11,1 (sentetik testte aynı ölçü %9,8); naif taban medyan %19,2. İlanların %48'i tahminin ±%10'u içinde.
- Önceki yorum düzeltildi: Merkez'de referans m² kirası ilanlarla tutarlı (342 ve 330 TL); sorun küçük ilçelerde. Lapseki, Çan ve Gelibolu'da ilanlardaki m² kirası referanstan yüksek, model bu ilçeleri ucuz buluyor. Merkez'deki −%8'lik sapma özellik çarpanlarından kaynaklanıyor olabilir.
- Rapora "10. Gerçek İlanlarda İlk Sonuçlar" bölümü eklendi (sonraki bölümler 11–12 oldu); Özet, 3.4, test tablosu (137 test), Tartışma ve Sonuç güncellendi.
- Sunuma "Gerçek ilanlarda ilk sınama" slaytı eklendi (16 slayt); Sınırlılıklar, test, plan ve kapanış slaytları güncellendi.
- Test: +2 (değerlendirme hesapları). Toplam 120 pytest + 17 Vitest = 137.

### Ek — Canlı ortama hazırlık (12 Aralık 2026)
- Arayüz ve API tek sunucudan yayınlanacak şekilde `backend/sunucu.py` eklendi: API `/api` altında, diğer yollar derlenmiş arayüzü döndürür; `/ilan/12` gibi doğrudan açılan sayfalar React yönlendiricisine bırakılır.
- Sorun–çözüm: FastAPI'de alt uygulama olarak bağlanan API'nin başlangıç işlemleri (model ve veritabanı yükleme) kendiliğinden çalışmıyor; ana uygulamanın başlangıcından çağrıldı.
- `Dockerfile` (arayüz derleme + Python sunucu), `requirements-sunucu.txt` (yalnızca çalışma zamanı paketleri, sürümler model dosyasının üretildiği ortamla aynı) ve `render.yaml` eklendi.
- Eğitilmiş model ve sentetik veri artık depoda tutuluyor (toplam ~440 kB), böylece sunucu ek eğitim yapmadan açılıyor.
- Yerelde canlı ortam ayarıyla denendi: liste, ilan detayı ve fiyat kontrolü 8080 portunda tek adresten çalıştı.
- 3 yeni test (API ve arayüz tek adresten, klasör dışına erişim engeli, arayüz yoksa açıklayıcı mesaj).
- Canlıya alındı (13 Aralık 2026): https://adil-kira.onrender.com — Render ücretsiz planı, Docker; ilk kurulum 1 dk 11 sn. Canlıda sağlık kontrolü, ilan listesi, ilan detayı ve /tahmin uç noktası doğrulandı.
- Rapora 8.4 "Canlı ortam" alt bölümü eklendi; rapor ve slaytlardaki test sayısı 140'a (123 pytest + 17 Vitest) güncellendi; kapanış, arayüz ve test slaytlarına canlı adres eklendi.

### Ek — Gerçek ilanlar sitede (16 Aralık 2026)
- Elle derlenen 31 gerçek Çanakkale ilanı, 4000 sentetik ilanla birlikte sitede gösteriliyor. Veritabanına `kaynak` sütunu (gercek / sentetik) eklendi; API'de `kaynak` filtresi var, varsayılan sıralamada gerçek ilanlar önce geliyor.
- Kaynak sitedeki ilan numaraları dışarı verilmiyor; gerçek ilanlara site içinde 900001'den başlayan yeni numaralar veriliyor. Satıcı adı ve telefon zaten dönüştürücüde alınmıyor.
- Model eğitimi değişmedi: gerçek ilanlar yalnızca gösteriliyor, sınav seti olarak kalıyor. Sitede görünen uyarı dağılımı (19 Uygun / 3 Biraz yüksek / 9 Yüksek) Bölüm 10'daki değerlendirmeyle aynı.
- Arayüz: ilan kartında ve detayda "Gerçek ilan" rozeti, detayda kaynak açıklaması, filtre panelinde "İlan kaynağı" seçimi, liste üstünde "ilanların çoğu sentetiktir" notu ve gerçek ilanlara tek tıkla geçiş.
- Veritabanı artık model sürümü yanında kaynak dosyaların imzasını da saklıyor; gerçek ilan dosyası değişince tablo kendiliğinden yeniden kuruluyor. Eski şemadaki veritabanı da otomatik yenileniyor.
- Testler: 8 yeni backend testi (iki kaynak, sıralama, filtre, numara gizleme, tahmin tutarlılığı, dosya değişince yenileme, dosya yoksa, eski şema) ve 1 arayüz testi. Toplam 131 pytest + 18 Vitest = 149.
- Rapor güncellendi (17 Aralık 2026): 8.5 "Gerçek ilanların sitede gösterilmesi" eklendi; test sayıları 149 (131 backend/ML + 18 arayüz) yapıldı, test tablosunda Backend 41, Arayüz 18. PDF yeniden dışa aktarıldı (A4, 26 sayfa).
