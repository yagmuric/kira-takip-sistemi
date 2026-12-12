"""Tahmin servisi: kayıtlı modeli yükler; tahmin, uyarı ve açıklama üretir.

Model eğitimiyle aynı özellik (`ml.ozellikler`), uyarı (`ml.uyari`) ve açıklama
(`ml.aciklama`) kodunu kullanır; böylece canlı sistem değerlendirilen sistemle birebir aynıdır.
"""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from ml import config
from ml.aciklama import Aciklama, Aciklayici
from ml.ozellikler import ilce_referans_tablosu, ozellik_hazirla
from ml.uyari import fiyat_farki_yuzde, uyari_sinifi
from ml.veri_uretici import referans_yukle


class ModelBulunamadi(RuntimeError):
    pass


class TahminServisi:
    def __init__(self, model_yolu: Path, bilgi_yolu: Path, arka_plan: pd.DataFrame):
        if not model_yolu.exists():
            raise ModelBulunamadi(
                f"Model dosyası yok: {model_yolu}. Önce `python -m ml.model_karsilastirma` çalıştırın.")
        self.model = joblib.load(model_yolu)
        self.bilgi: dict = json.loads(bilgi_yolu.read_text(encoding="utf-8")) if bilgi_yolu.exists() else {}
        self.referans = referans_yukle()
        self.ilceler = ilce_referans_tablosu(self.referans)
        self.aciklayici = Aciklayici(self.model, ozellik_hazirla(arka_plan, self.referans))

    # --- Bilgi ---------------------------------------------------------------
    @property
    def model_adi(self) -> str:
        return self.bilgi.get("model", "bilinmiyor")

    @property
    def surum(self) -> str:
        """Model değiştiğinde veritabanındaki tahminlerin yenilenmesi için kullanılır."""
        return f"{self.model_adi}|{self.bilgi.get('egitim_tarihi', '')}|{self.bilgi.get('egitim_ilan_sayisi', '')}"

    @property
    def hata_payi_yuzde(self) -> float:
        """Testte ölçülen ortalama yüzde hata (MAPE). Bilinmiyorsa temkinli bir varsayılan."""
        return float(self.bilgi.get("test_metrikleri", {}).get("MAPE_adil", 10.0))

    def ilce_gecerli_mi(self, il: str, ilce: str) -> bool:
        return (il, ilce) in self.ilceler

    # --- Tahmin --------------------------------------------------------------
    def tahmin_et(self, ham: pd.DataFrame) -> np.ndarray:
        return self.model.predict(ozellik_hazirla(ham[config.OZELLIK_SUTUNLARI], self.referans))

    def degerlendir(self, ham: pd.DataFrame) -> pd.DataFrame:
        """Her ilan için tahmini adil kira, fiyat farkı (%) ve uyarı sınıfı."""
        tahmin = self.tahmin_et(ham)
        return pd.DataFrame({
            "tahmini_adil_kira": tahmin,
            "fark_yuzde": fiyat_farki_yuzde(ham["kira"], tahmin),
            "uyari": uyari_sinifi(ham["kira"], tahmin),
        }, index=ham.index)

    def acikla(self, ilan: pd.DataFrame) -> Aciklama:
        return self.aciklayici.acikla(ozellik_hazirla(ilan[config.OZELLIK_SUTUNLARI], self.referans))

    def aralik(self, tahmin: float) -> tuple[float, float]:
        p = self.hata_payi_yuzde / 100
        return tahmin * (1 - p), tahmin * (1 + p)
