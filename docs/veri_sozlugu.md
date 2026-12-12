# 📖 Veri Sözlüğü

Sistemde kullanılan tüm ilan alanlarının açıklaması. Sentetik veri (`data/processed/sentetik_ilanlar.csv`) ve elle toplanan gerçek veri (`data/raw/gercek_ilanlar_sablon.csv`) **aynı sütun adlarını** kullanır.

## İlan Alanları

| Sütun | Tür | Açıklama | Geçerli değerler / örnek |
|---|---|---|---|
| `ilan_id` | tam sayı | İlanın benzersiz numarası | 1, 2, 3… |
| `il` | metin | İl | Çanakkale, İstanbul |
| `ilce` | metin | İlçe | Merkez, Biga, Kadıköy… (bkz. `data/reference/ilce_m2_kira.json`) |
| `ev_tipi` | metin | Konut tipi | Daire, Müstakil Ev, Rezidans |
| `oda_sayisi` | metin | Oda + salon | 1+0, 1+1, 2+1, 3+1, 4+1 |
| `brut_m2` | tam sayı | Brüt alan (m²) | 95 |
| `bina_yasi` | tam sayı | Binanın yaşı (yıl) | 0 = sıfır bina |
| `bulundugu_kat` | tam sayı | Dairenin katı | -1 = bodrum, 0 = zemin/giriş |
| `toplam_kat` | tam sayı | Binanın kat sayısı | 5 |
| `asansor` | True/False | Asansör var mı | True |
| `otopark` | True/False | Otopark var mı | False |
| `esyali` | True/False | Eşyalı mı | False |
| `site_icerisinde` | True/False | Site içinde mi | False |
| `balkon` | True/False | Balkon var mı | True |
| `isitma` | metin | Isıtma tipi | Kombi (Doğalgaz), Merkezi, Klima, Soba |
| `kira` | tam sayı | **İlandaki aylık kira (TL)** – ev sahibinin istediği fiyat | 28000 |

## Sadece Sentetik Veride Olan Alanlar

Gerçek hayatta bilinemeyen, yalnızca **uyarı sisteminin başarısını ölçmek** için üretilen alanlar:

| Sütun | Açıklama |
|---|---|
| `adil_kira` | Evin "gerçek" piyasa değeri (TL). Model bunu hiç görmez. |
| `fazla_fiyatli` | `kira > adil_kira × 1.10` ise True. Kırmızı uyarının doğru verilip verilmediğini ölçmek için kullanılır. |

## Sadece Gerçek Veri Şablonunda Olan Alanlar

| Sütun | Açıklama |
|---|---|
| `kaynak_site` | İlanın bulunduğu site (not amaçlı) |
| `ilan_tarihi` | İlanın görüldüğü tarih (YYYY-AA-GG) |

## Gerçek İlan Toplama Rehberi

1. `data/raw/gercek_ilanlar_sablon.csv` dosyasını Excel ile açın, **farklı kaydet** ile `gercek_ilanlar.csv` adında kopyalayın. Örnek satırı silin.
2. Çanakkale'deki ilanlardan **50–100 adet** girin. Mümkünse farklı ilçe, oda sayısı ve fiyat seviyelerinden çeşitli ilanlar seçin.
3. Evet/hayır alanlarına `True` veya `False` yazın.
4. Değerleri yukarıdaki "Geçerli değerler" sütunundaki yazımla **birebir aynı** girin (ör. `Kombi (Doğalgaz)`).
5. Kişisel bilgi (telefon, isim, adres) **girmeyin**.
6. Kaydederken biçim olarak **CSV UTF-8 (virgülle ayrılmış)** seçin.

### Hızlı yol: kopyala-yapıştır

İlanlar elle bakılarak toplanır; otomatik veri çekme (bot) kullanılmaz. Yazım işini hızlandırmak için:

1. İlan sayfasında fiyat ve konum satırından ("Çanakkale / Merkez / … Mh.") başlayıp ilan bilgileri listesinin sonuna kadar seçip kopyalayın.
2. `data/raw/ilan_metinleri.txt` dosyasına yapıştırın; ilanların arasına tek başına bir satırda `---` yazın.
3. `python -m ml.ilan_ayristir` komutunu çalıştırın. Sonuç `data/raw/gercek_ilanlar.csv` dosyasına yazılır; okunamayan ilanlar nedeniyle birlikte listelenir.

Dönüştürücü yalnızca şablondaki alanları okur. Satıcı adı ve telefon gibi bilgiler CSV'ye yazılmaz. `ilan_metinleri.txt` bu bilgileri içerebileceği için paylaşılmaz (`.gitignore`). Bu yolda `ilan_id` sitedeki ilan numarasıdır; aynı ilan iki kez yapıştırılırsa bir kez alınır.

## Sentetik Veri Nasıl Üretiliyor?

```
adil_kira = ilçe_m²_kirası × brüt_m² × (özellik çarpanları) × gizli_kalite_gürültüsü
kira      = adil_kira × (1 + sapma)
```

- **İlçe m² kirası:** Emlakjet Kira Endeksi, Kasım 2026
- **Özellik çarpanları** (varsayım, `ml/veri_uretici.py` içinde ayarlanabilir):

| Özellik | Çarpan |
|---|---|
| Rezidans / Müstakil Ev | ×1.25 / ×0.95 |
| Bina yaşı 0–5 / 6–10 / 11–20 / 21–30 / 30+ | ×1.10 / ×1.04 / ×1.00 / ×0.92 / ×0.85 |
| Bodrum / Zemin / En üst kat | ×0.85 / ×0.94 / ×0.97 |
| Asansör, Otopark, Eşyalı, Site, Balkon | ×1.05, ×1.04, ×1.15, ×1.08, ×1.02 |
| Isıtma: Merkezi / Klima / Soba | ×1.02 / ×0.93 / ×0.85 |
| Büyüklük | (m² / 90)^−0.10 (küçük evlerin m² fiyatı yüksek) |

- **Gizli kalite gürültüsü:** modelin göremeyeceği etkenler (manzara, tadilat…) için ~%7 rastgele sapma
- **Sapma:** ilanların ~%80'i adil fiyata yakın (±%4), ~%20'si bilerek %15–45 fazla fiyatlı
