# 🏠 Yapay Zeka Destekli Kira Takip Sistemi

> Kiracıların kendilerine uygun kiralık evleri filtreleyerek bulabildiği, yapay zekanın her ilan için **adil kira değerini tahmin edip** ev sahibinin istediği fiyatla karşılaştırdığı ve piyasanın üzerindeki ilanlar için **uyarı verdiği** bir sistem.

**Tür:** Bitirme Projesi (2 dönem)
**Pilot bölge:** Çanakkale (+ İstanbul)
**Durum:** 🚧 1. Dönem – Geliştirme aşamasında
**Canlı demo:** https://adil-kira.onrender.com (ilanlar sentetiktir; ücretsiz sunucu boşta uyuduğu için ilk açılış ~1 dakika sürebilir)

---

## 📌 İçindekiler

1. [Problem](#-problem)
2. [Çözüm](#-çözüm)
3. [Temel Özellikler](#-temel-özellikler)
4. [Fiyat Değerlendirme Mantığı](#-fiyat-değerlendirme-mantığı)
5. [Sistem Mimarisi](#-sistem-mimarisi)
6. [Teknoloji Yığını](#-teknoloji-yığını)
7. [Veri](#-veri)
8. [Proje Yapısı](#-proje-yapısı)
9. [Kurulum ve Çalıştırma](#-kurulum-ve-çalıştırma)
10. [Yol Haritası](#-yol-haritası)

---

## ❗ Problem

Son yıllarda kira fiyatları hızla artmış ve büyük farklılıklar göstermeye başlamıştır. Kiracılar bir ilanın fiyatının **makul olup olmadığını** anlamakta zorlanmakta, bazı ev sahipleri ise piyasa değerinin çok üzerinde fiyatlar talep etmektedir. Çanakkale gibi öğrenci yoğunluğu yüksek şehirlerde bu sorun daha da belirgindir.

## 💡 Çözüm

Sistem, evin özelliklerine (konum, m², oda sayısı, bina yaşı, asansör, otopark, eşya durumu vb.) bakarak bir makine öğrenmesi modeli ile **olması gereken kira değerini** tahmin eder ve ilanın fiyatıyla karşılaştırır. Fiyat, tahmin edilen değerin **%10'undan fazla** üzerindeyse kullanıcı **kırmızı uyarı** ile bilgilendirilir.

## ✨ Temel Özellikler

| Özellik | Açıklama | Dönem |
|---|---|---|
| 🔍 Detaylı filtreleme | İl, ilçe, ev tipi, oda sayısı, bina yaşı, asansör, otopark, eşya, fiyat aralığı… | 1 |
| 🤖 Adil kira tahmini | Makine öğrenmesi modeli ile her ilan için tahmini kira | 1 |
| 🚦 Fiyat uyarısı | 🟢 Uygun / 🟡 Biraz yüksek / 🔴 %10'dan fazla yüksek | 1 |
| 🧠 "Neden bu fiyat?" | SHAP ile tahminin açıklanması (hangi özellik fiyatı ne kadar etkiledi) | 1 |
| 📱 Mobil erişim | PWA: telefondan uygulama gibi kullanılabilir | 1 |
| 🗺️ Bölge ısı haritası | İlçe bazında ortalama kira haritası | 2 |
| 📈 Kira artış takibi | Sözleşme bilgisine göre yasal artış sınırı (TÜFE 12 aylık ort.) hesaplama | 2 |
| 💬 Doğal dille arama | "Merkez'de asansörlü 2+1" yazınca filtrelerin otomatik dolması | 2 |
| 🏷️ Ev sahibi paneli | İlan verirken önerilen kira değeri | 2 |

## 🚦 Fiyat Değerlendirme Mantığı

```
fark (%) = (ilan fiyatı − tahmini adil kira) / tahmini adil kira × 100
```

| Durum | Koşul | Anlamı |
|---|---|---|
| 🟢 **Uygun** | fark ≤ %5 | Fiyat piyasa değerinde, altında ya da modelin hata payı içinde |
| 🟡 **Biraz yüksek** | %5 < fark ≤ %10 | Kabul edilebilir aralıkta, pazarlık önerilir |
| 🔴 **Yüksek** | fark > %10 | Piyasa değerinin belirgin şekilde üzerinde |

> Not: 🟢 sınırı %0 yerine **%5** seçildi. Modelin tipik hatası ~%6 olduğundan, adil kiranın %0–5 üzerindeki bir ilanı "uygun"dan güvenilir şekilde ayırmak mümkün değil (bkz. [model karşılaştırması](docs/model_karsilastirma.md), bölüm 4.5). Modelin hata payı da raporlanır.

## 🏗️ Sistem Mimarisi

```
┌─────────────────────────────┐
│  Frontend (PWA)             │  React + Vite + Tailwind
│  Telefon + bilgisayar       │
└──────────────┬──────────────┘
               │ REST API (JSON)
┌──────────────▼──────────────┐
│  Backend: FastAPI (Python)  │  İlanlar, filtreleme
│  ├─ Tahmin servisi          │  Log-doğrusal (Huber) model + SHAP
│  └─ Fiyat karşılaştırma     │  🟢 / 🟡 / 🔴 kararı
└──────────────┬──────────────┘
┌──────────────▼──────────────┐
│  SQLite                     │  İlanlar
└─────────────────────────────┘
```

## 🧰 Teknoloji Yığını

| Katman | Teknoloji |
|---|---|
| Veri & ML | Python 3.12, pandas, NumPy, scikit-learn, LightGBM, SHAP |
| Backend | FastAPI, SQLite |
| Frontend | React, Vite, Tailwind CSS, PWA |
| Test | pytest, Vitest + Testing Library |

## 📊 Veri

Çanakkale için hazır, ilan bazlı ve açık bir veri seti bulunmadığından 1. dönemde iki kaynak kullanılır:

1. **Gerçek verilerle ayarlanmış sentetik veri** – İlçe bazında ortalama m² kira değerleri ([Emlakjet Kira Endeksi, Kasım 2026](https://www.emlakjet.com/emlak-piyasasi/kiralik-konut)) referans alınarak, evin özelliklerine göre kurallı ve gürültülü fiyatlar üretilir. → `ml/veri_uretici.py`
2. **Gerçek örneklem** – Çanakkale'den elle derlenen gerçek ilanlar (şu an 31, hedef 50), modelin gerçek dünyadaki başarısını test etmek için kullanılır. → `data/raw/gercek_ilanlar_sablon.csv`, sonuçlar: [docs/gercek_degerlendirme.md](docs/gercek_degerlendirme.md)

2. dönemde model gerçek ilan verisiyle yeniden eğitilecektir. Detaylar: [docs/veri_sozlugu.md](docs/veri_sozlugu.md)

## 📁 Proje Yapısı

```
Kira Takip Sistemi/
├── README.md               ← Bu dosya
├── requirements.txt        ← Python bağımlılıkları
├── data/
│   ├── reference/          ← İlçe bazında referans m² kira değerleri
│   ├── raw/                ← Elle toplanan gerçek ilanlar
│   └── processed/          ← Üretilen / işlenmiş veri setleri
├── ml/                     ← Veri üretimi, model eğitimi, değerlendirme
├── backend/                ← FastAPI uygulaması
├── frontend/               ← React PWA
├── tests/                  ← Backend / ML testleri (pytest); arayüz testleri frontend/src/testler
└── docs/                   ← Veri sözlüğü, geliştirme günlüğü, rapor notları
```

## ⚙️ Kurulum ve Çalıştırma

```powershell
# 1) Sanal ortam oluştur ve etkinleştir
python -m venv .venv
.venv\Scripts\Activate.ps1

# 2) Bağımlılıkları yükle
pip install -r requirements.txt

# 3) Sentetik veri setini üret
python -m ml.veri_uretici

# 4) Keşifsel analiz grafiklerini üret (docs/figurler/)
python -m ml.kesifsel_analiz

# 5) Modelleri karşılaştır, en iyisini models/ klasörüne kaydet
python -m ml.model_karsilastirma

# 6) SHAP açıklanabilirlik analizi
python -m ml.shap_analizi

# 7) Gerçek ilanlar: kopyalanan ilan metinlerini şablona çevir, modeli değerlendir
python -m ml.ilan_ayristir        # data/raw/ilan_metinleri.txt → data/raw/gercek_ilanlar.csv
python -m ml.gercek_degerlendirme

# Testleri çalıştır
pytest

# 8) API'yi başlat → http://127.0.0.1:8000/docs
uvicorn backend.main:app --reload

# 9) Arayüz (ayrı terminalde; Node.js 20+ gerekir) → http://localhost:5173
cd frontend
npm install
npm run dev
npm test          # arayüz testleri
```

Arayüz ayrıntıları: [docs/frontend.md](docs/frontend.md)

### Canlı ortam (tek sunucu)

Canlı ortamda arayüz ve API aynı adresten yayınlanır: `/api/...` istekleri FastAPI'ye gider,
diğer yollar derlenmiş arayüzü (`frontend/dist`) döndürür ([backend/sunucu.py](backend/sunucu.py)).

```bash
# Yerelde deneme → http://127.0.0.1:8080
cd frontend && npm run build && cd ..
uvicorn backend.sunucu:app --port 8080
```

Yayın için [Dockerfile](Dockerfile) arayüzü derler ve yalnızca çalışma zamanı paketlerini
([requirements-sunucu.txt](requirements-sunucu.txt)) kurar. [render.yaml](render.yaml), Render.com'un
ücretsiz planında depodan otomatik yayın tanımıdır. Ücretsiz planda sunucu 15 dakika boşta kalınca
uyur; ilk açılış yaklaşık bir dakika sürebilir.

## 🗺️ Yol Haritası

### 1. Dönem (Teslim: ~30 Aralık 2026)

- [x] Proje yapısı ve dokümantasyon
- [x] Sentetik veri üretici + testler
- [x] Gerçek ilan örneklemi ve ilk değerlendirme: 31 ilan (Çanakkale) → [docs/gercek_degerlendirme.md](docs/gercek_degerlendirme.md)
- [ ] Gerçek ilan örneklemini 50 ilana genişletme
- [x] Keşifsel veri analizi (grafikler) → [docs/kesifsel_analiz.md](docs/kesifsel_analiz.md)
- [x] Model karşılaştırma: Linear Regression / Random Forest / LightGBM → [docs/model_karsilastirma.md](docs/model_karsilastirma.md)
- [x] 🟢 için %5 tolerans bandı (model hata payı)
- [x] SHAP ile açıklanabilirlik → [docs/aciklanabilirlik.md](docs/aciklanabilirlik.md)
- [x] FastAPI: ilan listeleme, filtreleme, tahmin, uyarı, açıklama → [docs/backend_api.md](docs/backend_api.md)
- [x] React PWA: filtre ekranı, ilan kartları, ilan detayı, fiyat kontrol → [docs/frontend.md](docs/frontend.md)
- [ ] 1. dönem raporu

### 2. Dönem

- [ ] Gerçek ilan verisiyle yeniden eğitim
- [ ] Bölge ısı haritası
- [ ] Kira artış takip modülü
- [ ] Doğal dille arama
- [ ] Ev sahibi paneli, kullanıcı hesapları
