"""Model girdisi olarak kullanılan türetilmiş özellikler.

Model eğitimi, backend tahmin servisi ve SHAP açıklaması aynı fonksiyonu kullanır;
böylece eğitimde ve canlı tahminde özellikler birebir aynı hesaplanır.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ml import config
from ml.veri_uretici import referans_yukle

ODA_NUMARASI = {oda: i + 1 for i, oda in enumerate(config.ODA_SAYILARI)}  # 1+0 -> 1 ... 4+1 -> 5
YAS_SINIRLARI = [-1, 5, 10, 20, 30, 200]
YAS_ETIKETLERI = ["0-5", "6-10", "11-20", "21-30", "30+"]

BOOL_SUTUNLAR = ["asansor", "otopark", "esyali", "site_icerisinde", "balkon"]
KATEGORIK_SUTUNLAR = ["il", "ilce", "ev_tipi", "isitma"]

# Ağaç modelleri (Random Forest, LightGBM) için
AGAC_SAYISAL = [
    "brut_m2", "bina_yasi", "bulundugu_kat", "toplam_kat", "oda_no", "ilce_ref_m2",
    "kat_bodrum", "kat_zemin", "kat_en_ust", *BOOL_SUTUNLAR,
]
# Doğrusal modeller için (ilçe bilgisi ilce_ref_m2 ile sayısal olarak girer)
DOGRUSAL_KATEGORIK = ["il", "ev_tipi", "isitma"]
DOGRUSAL_HAM_SAYISAL = AGAC_SAYISAL
DOGRUSAL_LOG_SAYISAL = [
    "log_brut_m2", "log_ilce_ref_m2", "bulundugu_kat", "toplam_kat", "oda_no",
    "kat_bodrum", "kat_zemin", "kat_en_ust", *BOOL_SUTUNLAR,
]


def ilce_referans_tablosu(referans: dict | None = None) -> dict[tuple[str, str], float]:
    referans = referans or referans_yukle()
    return {(il, ilce): v for il, d in referans["iller"].items() for ilce, v in d["ilceler"].items()}


def ozellik_hazirla(df: pd.DataFrame, referans: dict | None = None) -> pd.DataFrame:
    """Ham ilan tablosuna model özelliklerini ekler (orijinal sütunlar korunur)."""
    tablo = ilce_referans_tablosu(referans)
    df = df.copy()
    bilinmeyen = {(il, ilce) for il, ilce in zip(df["il"], df["ilce"])} - set(tablo)
    if bilinmeyen:
        raise ValueError(f"Referansta olmayan il/ilçe: {sorted(bilinmeyen)}")

    df["ilce_ref_m2"] = [tablo[(il, ilce)] for il, ilce in zip(df["il"], df["ilce"])]
    df["oda_no"] = df["oda_sayisi"].map(ODA_NUMARASI)
    df["kat_bodrum"] = (df["bulundugu_kat"] < 0).astype(int)
    df["kat_zemin"] = (df["bulundugu_kat"] == 0).astype(int)
    df["kat_en_ust"] = ((df["bulundugu_kat"] == df["toplam_kat"]) & (df["toplam_kat"] >= 3)).astype(int)
    for s in BOOL_SUTUNLAR:
        df[s] = df[s].astype(int)
    df["log_brut_m2"] = np.log(df["brut_m2"])
    df["log_ilce_ref_m2"] = np.log(df["ilce_ref_m2"])
    df["yas_grubu"] = pd.cut(df["bina_yasi"], bins=YAS_SINIRLARI, labels=YAS_ETIKETLERI).astype(str)
    return df
