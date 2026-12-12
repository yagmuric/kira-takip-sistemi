# Frontend: React PWA ("Adil Kira")

Kullanıcının ilanları filtrelediği, her ilanın adil kira tahminini ve 🟢/🟡/🔴 uyarısını gördüğü, "Neden bu fiyat?" açıklamasını okuduğu ve başka yerde gördüğü bir ilanın fiyatını kontrol ettiği arayüz. Telefona uygulama gibi kurulabilir (PWA).

## 1. Teknoloji

| Parça | Seçim | Neden |
|---|---|---|
| Arayüz | React 19 | Bileşen yapısı, yaygın ve iyi belgelenmiş |
| Derleme | Vite 8 | Hızlı geliştirme sunucusu, API vekili (proxy) |
| Stil | Tailwind CSS 4 (`@theme` renk değişkenleri) | Tutarlı renk / boşluk sistemi, mobil öncelikli yazım |
| Sayfa geçişi | react-router-dom 7 | `/`, `/ilan/:id`, `/fiyat-kontrol` |
| PWA | vite-plugin-pwa 2 (Workbox) | Manifest, simgeler, service worker, çevrimdışı kabuk |
| Test | Vitest 5 + Testing Library + jsdom | Vite ile aynı yapılandırma |

Çalışma zamanı bağımlılığı yalnızca React, React DOM ve React Router'dır. Grafik kütüphanesi kullanılmadı; şelale grafiği düz HTML/CSS ile çizildi. Derlenmiş JS 290 kB (gzip **91 kB**), CSS 22 kB (gzip 5 kB).

## 2. Ekranlar

| Ekran | Adres | İçerik | API |
|---|---|---|---|
| İlan listesi | `/` | Filtre paneli (masaüstünde sol sütun, telefonda alttan açılan çekmece), sıralama, ilan kartları, sayfalama | `/secenekler`, `/ilanlar` |
| İlan detayı | `/ilan/:id` | İlan fiyatı ve tahmini adil kira, olası aralık (± model hata payı), uyarı kutusu, "Neden bu fiyat?" şelalesi, özellik tablosu | `/ilanlar/{id}` |
| Fiyat kontrol | `/fiyat-kontrol` | Form → tahmin, uyarı ve açıklama (kira girilmezse yalnızca tahmin) | `/secenekler`, `POST /tahmin` |

Ekran görüntüleri: `docs/figurler/16_arayuz_ilan_listesi.png`, `17_arayuz_ilan_detayi.png`, `18_arayuz_mobil_detay.png`.

### Filtreler
İl / ilçe (aramalı ilçe listesi, ilan sayılarıyla), fiyat değerlendirmesi (🟢/🟡/🔴), kira ve m² aralığı, oda sayısı, ev tipi, ısıtma, en fazla bina yaşı ve beş "Farketmez / Var / Yok" özelliği (eşya, asansör, otopark, site, balkon). Sıralama: önerilen, en avantajlı, en pahalı (adil kiraya göre), fiyat ↑/↓, en geniş, en yeni bina.

### "Neden bu fiyat?" şelalesi
- İlçe ortalamasından başlar (Gün 5 kararı). Her satır bir özellik grubunun katkısıdır: mavi çubuk fiyatı artırır, kırmızı azaltır. Son satır tahmini adil kiradır.
- İlk 5 katkı ayrı gösterilir; kalanlar "Diğer n özellik" satırında birleşir. TL katkıları toplanır, yüzde katkıları çarpılır (model log ölçeğinde çalıştığı için).
- İlan fiyatı kesikli dikey çizgiyle gösterilir. Kullanıcı, tahminin fiyattan ne kadar uzak olduğunu ve farkın hangi özelliklerden geldiğini aynı grafikte görür.

## 3. Tasarım kararları

| Karar | Gerekçe |
|---|---|
| Filtreler adres çubuğunda (URL sorgu parametreleri), adları API ile aynı | Arama bağlantısı paylaşılabilir; yenileme ve geri tuşunda filtreler korunur; sorgu API'ye dönüştürülmeden iletilir |
| Filtre değişince sayfa 1'e dönülür; il değişince ilçe seçimleri silinir | Boş sayfada ya da başka ile ait ilçede kalmayı önler |
| Sayı alanları yazarken değil, alandan çıkınca / Enter'da uygulanır | Her tuşta API isteği atılmaz |
| Uyarı rozeti renk + simge (✓ / ! / ▲) + metin | Renk körlüğü olan kullanıcılar için renk tek başına anlam taşımaz |
| Rozetteki fark önce yuvarlanır, sonra işaret konur | "−%0" gibi kafa karıştırıcı bir gösterimi önler |
| Tahmin yanında olası aralık (± %6,4) | Tahminin kesin bir sayı olmadığını kullanıcıya göstermek |
| Mobil öncelikli yerleşim, telefonda filtre çekmecesi | Kullanıcıların çoğu ilanlara telefondan bakar |
| API adresi geliştirmede Vite vekili (`/api` → `127.0.0.1:8000`), dağıtımda `VITE_API_URL` | CORS ve adres ayarı tek yerde |
| Service worker: uygulama kabuğu önbellekte, API "önce ağ" | Tahminler her zaman güncel; bağlantı yoksa son yanıt gösterilir |
| Yükleniyor / hata / boş sonuç durumları ayrı bileşenler | Her ekranda tutarlı davranış; hata kutusunda "Tekrar dene" düğmesi |

## 4. Dosya yapısı

```
frontend/
├── index.html, vite.config.js, package.json
├── public/                  ← PWA simgeleri (192, 512, maskable, apple-touch, favicon)
└── src/
    ├── main.jsx, App.jsx    ← Giriş, üst menü, sayfa yönlendirme
    ├── index.css            ← Tailwind + renk değişkenleri (@theme)
    ├── api.js               ← API istemcisi (ApiHatasi)
    ├── kancalar.js          ← useApi: veri / hata / yükleniyor / yenile
    ├── filtreler.js         ← URL ↔ filtre yardımcıları
    ├── bicim.js             ← TL, yüzde, kat, bina yaşı metinleri
    ├── bilesenler/          ← IlanKarti, UyariRozeti, NedenBuFiyat, FiyatOzeti, FiltrePaneli, Durumlar
    ├── sayfalar/            ← IlanListesi, IlanDetay, FiyatKontrol
    └── testler/             ← Vitest testleri
```

## 5. Test ve doğrulama

- `npm test` → **17/17 test geçti**:
  - biçimlendirme;
  - rozet fark metni;
  - URL filtre mantığı (sayfa sıfırlama, il → ilçe temizleme, çoklu seçim, sayaç, temizle);
  - şelale adımları (birikimli başlangıç / bitiş, "Diğer" birleştirme, toplamın korunması);
  - form → istek gövdesi dönüşümü;
  - bileşen çizimi (rozet, ilan kartı, şelale).
- Uçtan uca: derlenmiş uygulama (`vite preview`) gerçek API ile çalıştırıldı. Ekranlar Edge'in başsız (headless) modunda 1400 px ve 500 px genişlikte görüntülenip kontrol edildi. Form isteği vekil üzerinden `/tahmin`'e ulaşıyor.
- Görsel kontrolde bulunup düzeltilen hatalar:
  - kartlar ızgara sütununu doldurmuyordu;
  - rozette "−%0" görünüyordu;
  - dar ekranda üst menü taşıyordu;
  - telefonda şelalenin değer sütunu çubukları sıkıştırıyordu.

## 6. Sınırlılıklar ve sonraki adımlar

- `npm audit`: 4 orta seviye uyarı var. Hepsi derleme aracı Workbox'ın bağımlılıklarında (`glob`, `minimatch`); tarayıcıya giden koda girmiyor. Önerilen düzeltme vite-plugin-pwa'yı eski sürüme düşürüyor (geriye uyumsuz), bu yüzden uygulanmadı. Eklenti güncellenince yeniden bakılacak.
- Kullanıcı hesabı, favoriler ve bildirim yok (2. dönem).
- Harita / ısı haritası yok (2. dönem).
- Çevrimdışıyken yalnızca daha önce açılmış sayfaların verisi görünür.
- Veriler sentetik; arayüz alt bilgisinde bu belirtiliyor.

## 7. Çalıştırma

```powershell
# Önce backend: uvicorn backend.main:app --reload   (port 8000)
cd frontend
npm install
npm run dev        # http://localhost:5173
npm test           # birim testleri
npm run build      # dist/ (PWA)
npm run preview    # derlenmiş sürüm: http://localhost:4173
```
