# 🔌 Backend (FastAPI)

**Kod:** `backend/` · **Testler:** `tests/test_backend.py`
**Çalıştırma:** `uvicorn backend.main:app --reload` → etkileşimli dokümantasyon: http://127.0.0.1:8000/docs

---

## 1. Mimari

```
İstek ──► FastAPI (backend/main.py)
            ├─ Şemalar ve doğrulama ......... backend/semalar.py   (Pydantic)
            ├─ Tahmin servisi ............... backend/servis.py    (model + açıklama)
            │     ├─ ml/ozellikler.py   ← eğitimle aynı özellik hesabı
            │     ├─ ml/uyari.py        ← eğitimle aynı 🟢/🟡/🔴 kuralı
            │     └─ ml/aciklama.py     ← "Neden bu fiyat?" (SHAP)
            └─ Veritabanı ................... backend/veritabani.py (SQLite)
                  └─ data/kira.db  (ilanlar + önceden hesaplanmış tahmin / fark / uyarı)
```

**Temel ilke: canlı sistem = değerlendirilen sistem.** Backend özellik hesabını, uyarı kuralını ve açıklamayı kendisi yeniden yazmaz; model değerlendirmesinde kullanılan `ml/` modüllerini doğrudan kullanır. Böylece raporda ölçülen başarı ile kullanıcının gördüğü sonuç arasında fark oluşmaz. Testlerle de doğrulandı: API'nin tahmini, modelin doğrudan tahminiyle aynı.

## 2. Uç Noktalar

| Yöntem | Yol | Açıklama |
|---|---|---|
| GET | `/saglik` | Sistem durumu, model adı, ilan sayısı, hata payı, uyarı dağılımı |
| GET | `/secenekler` | Filtre ekranı için iller ve ilçeler (ilan sayılarıyla), ev tipleri, oda sayıları, ısıtma tipleri, sıralamalar, fiyat ve m² aralıkları, uyarı eşikleri |
| GET | `/ilanlar` | Filtreleme, sıralama ve sayfalama ile ilan listesi |
| GET | `/ilanlar/{id}` | İlan detayı, tahmin aralığı ve "Neden bu fiyat?" açıklaması |
| POST | `/tahmin` | Herhangi bir ev için adil kira tahmini; ilan fiyatı verilirse uyarı da döner (ileride ev sahibi paneli bunu kullanacak) |

### `/ilanlar` filtreleri
`il`, `ilce` (çoklu), `ev_tipi` (çoklu), `oda_sayisi` (çoklu), `isitma` (çoklu), `uyari` (çoklu: `uygun` / `biraz_yuksek` / `yuksek`), `min_kira`, `max_kira`, `min_m2`, `max_m2`, `max_bina_yasi`, `asansor`, `otopark`, `esyali`, `site_icerisinde`, `balkon`, `siralama`, `sayfa`, `sayfa_boyutu` (en fazla 100).

**Sıralamalar:** `varsayilan`, `fiyat_artan`, `fiyat_azalan`, `firsat` (adil kiraya göre en avantajlı), `pahali` (adil kiraya göre en pahalı), `m2_azalan`, `yeni_bina`.

### Örnek: tahmin isteği
```http
POST /tahmin
{
  "il": "Çanakkale", "ilce": "Merkez", "ev_tipi": "Daire", "oda_sayisi": "2+1",
  "brut_m2": 95, "bina_yasi": 8, "bulundugu_kat": 2, "toplam_kat": 5,
  "asansor": true, "otopark": false, "esyali": false, "site_icerisinde": false,
  "balkon": true, "isitma": "Kombi (Doğalgaz)", "kira": 36000
}
```
```json
{
  "tahmini_adil_kira": 33010, "alt_sinir": 30880, "ust_sinir": 35130, "hata_payi_yuzde": 6.4,
  "uyari": {"kod": "biraz_yuksek", "etiket": "Biraz yüksek", "fark_yuzde": 9.1,
            "mesaj": "Fiyat, tahmini adil kiranın %9 üzerinde; pazarlık payı olabilir."},
  "aciklama": {
    "baslangic_etiketi": "Merkez, Çanakkale ortalama ilan", "baslangic_tl": 27796,
    "katkilar": [{"grup": "Büyüklük", "deger": "95 m²", "yuzde": 19.1, "tl": 5308}, "..."]
  }
}
```
*(Sayılar örnektir; güncel değerler için `/docs` sayfasından denenebilir.)*

## 3. Tasarım Kararları

| Karar | Gerekçe |
|---|---|
| Tahmin, fark ve uyarı veritabanına **önceden hesaplanıp** yazılıyor | "Yalnızca 🔴 ilanlar", "en avantajlı ilanlar" gibi filtre ve sıralamalar doğrudan SQL ile, her istekte 4.000 tahmin yapmadan çalışır |
| Model sürümü `meta` tablosunda tutuluyor; sürüm değişince tahminler **otomatik yenileniyor** | Model yeniden eğitildiğinde veritabanındaki eski tahminler kullanılmaz |
| Açıklama istek anında hesaplanıyor | Kapalı formdaki hesap milisaniyeler sürüyor; saklamaya gerek yok |
| Sentetik veriye özel `adil_kira` ve `fazla_fiyatli` sütunları veritabanına **hiç alınmıyor** | Bunlar yalnızca değerlendirme içindir; gerçek sistemde bilinmezler. Test bu sızıntıyı kontrol ediyor. |
| Tahmin aralığı = tahmin ± testte ölçülen MAPE (%6,4) | Kullanıcıya tahminin kesin olmadığını basit bir dille gösterir |
| Gösterilen TL değerleri 10 TL'ye yuvarlanıyor; uyarı yuvarlanmamış tahminden hesaplanıyor | İlk denemede 50 TL'ye yuvarlama, sınıra yakın ilanlarda görünen sayılarla etiketi çelişkili gösterdi (ör. ekranda %9,96, etikette "Yüksek") |
| Sıralama ifadeleri beyaz listeden seçiliyor, tüm değerler parametreli sorguyla veriliyor | SQL enjeksiyonuna karşı koruma (testle doğrulandı) |
| İl / ilçe referans dosyasına göre doğrulanıyor | Model bilmediği bir ilçe için tahmin yapamaz; anlaşılır bir hata mesajı döner (422) |
| CORS yalnızca frontend geliştirme adresine (localhost:5173) açık | Gereksiz erişime izin verilmez; `KIRA_CORS` ortam değişkeniyle değiştirilebilir |
| İlçeler Türk alfabesine göre sıralanıyor | Standart sıralama Ç, Ş, Ü ile başlayan ilçeleri listenin sonuna atıyordu |

## 4. Testler (`tests/test_backend.py`, 30 test)

Testler gerçek model ve veritabanına dokunmaz. Her çalıştırmada geçici bir klasörde 1.500 ilanlık veri üretilir, model eğitilip kaydedilir ve boş bir veritabanıyla başlanır.

- **Doğruluk:** API tahmini = modelin doğrudan tahmini; açıklamanın toplamı = tahmin; uyarı sınıfları eşiklere göre doğru (%−10 → 🟢, %+4 → 🟢, %+8 → 🟡, %+30 → 🔴).
- **Filtreler:** Birleşik filtre sonucu, aynı filtrenin pandas ile doğrudan hesaplanmasıyla birebir aynı. Sayfalar çakışmıyor, sıralamalar doğru.
- **Doğrulama:** Geçersiz sıralama, uyarı kodu, oda sayısı, sayfa, m², kat > toplam kat, desteklenmeyen ilçe ve negatif fiyat reddediliyor (422). Olmayan ilan için 404 dönüyor.
- **Güvenlik:** SQL enjeksiyonu denemesi zararsız; gerçek adil kira bilgisi API'den dışarı verilmiyor.
- **Yaşam döngüsü:** İkinci açılışta veri yeniden yüklenmiyor; model sürümü değişince tahminler yenileniyor.

Ayrıca sunucu gerçek olarak (`uvicorn`) başlatılıp `/saglik`, `/ilanlar`, `/docs` ve CORS ön kontrolü dışarıdan istekle denendi.

## 5. Sınırlılıklar ve Sonraki Adımlar

- Şu an yalnızca okuma ve tahmin var; ilan ekleme / düzenleme (ev sahibi paneli) ve kullanıcı hesapları 2. dönem planında.
- Veritabanı sentetik veriyle dolduruluyor. Gerçek ilanlar toplanınca aynı yükleme mekanizmasıyla eklenebilir.
- Açıklama modülü log-doğrusal modele özel. Yedek model (LightGBM) seçilirse açıklama için SHAP `TreeExplainer` kullanılmalı.
