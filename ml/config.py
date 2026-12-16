"""Projenin ortak ayarları: dosya yolları, sütun adları ve izin verilen değerler.

Veri üretici, model eğitimi ve backend aynı tanımları buradan kullanır;
böylece bir sütun adı tek yerden değiştirilir.
"""
from pathlib import Path

# --- Dosya yolları ---------------------------------------------------------
PROJE_KOKU = Path(__file__).resolve().parent.parent
VERI_KLASORU = PROJE_KOKU / "data"
REFERANS_DOSYASI = VERI_KLASORU / "reference" / "ilce_m2_kira.json"
SENTETIK_VERI_DOSYASI = VERI_KLASORU / "processed" / "sentetik_ilanlar.csv"
GERCEK_VERI_SABLONU = VERI_KLASORU / "raw" / "gercek_ilanlar_sablon.csv"
GERCEK_VERI_DOSYASI = VERI_KLASORU / "raw" / "gercek_ilanlar.csv"  # ml.ilan_ayristir çıktısı

# --- Kategorik değerler ----------------------------------------------------
EV_TIPLERI = ["Daire", "Müstakil Ev", "Rezidans"]
ODA_SAYILARI = ["1+0", "1+1", "2+1", "3+1", "4+1"]
ISITMA_TIPLERI = ["Kombi (Doğalgaz)", "Merkezi", "Klima", "Soba"]

# --- Sütunlar --------------------------------------------------------------
# Modelin girdi olarak kullanacağı özellikler
OZELLIK_SUTUNLARI = [
    "il",
    "ilce",
    "ev_tipi",
    "oda_sayisi",
    "brut_m2",
    "bina_yasi",
    "bulundugu_kat",
    "toplam_kat",
    "asansor",
    "otopark",
    "esyali",
    "site_icerisinde",
    "balkon",
    "isitma",
]
HEDEF_SUTUN = "kira"  # İlandaki (ev sahibinin istediği) aylık kira, TL

# Sadece sentetik veride bulunan, doğrulama amaçlı sütunlar
# (gerçek hayatta bilinmez; uyarı sisteminin başarısını ölçmek için kullanılır)
SENTETIK_EK_SUTUNLAR = ["adil_kira", "fazla_fiyatli"]

TUM_SUTUNLAR = ["ilan_id"] + OZELLIK_SUTUNLARI + [HEDEF_SUTUN]

# --- Fiyat uyarı eşikleri (yüzde) -----------------------------------------
# Yeşil için %5 tolerans: modelin tipik hatası ~%6 olduğundan adil kiranın %0–5 üzerindeki
# ilanlar güvenilir şekilde "uygun"dan ayrılamıyor (bkz. docs/model_karsilastirma.md, 4.5)
UYARI_ESIGI_SARI = 5.0    # fark > %5  -> sarı
UYARI_ESIGI_KIRMIZI = 10.0  # fark > %10 -> kırmızı
