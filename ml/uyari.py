"""Fiyat uyarı mantığı: 🟢 Uygun / 🟡 Biraz yüksek / 🔴 Yüksek.

Model değerlendirmesi ve backend aynı fonksiyonu kullanır.

    fark (%) = (ilan fiyatı − tahmini adil kira) / tahmini adil kira × 100
    fark ≤ %5          -> 0  Uygun        (%5 tolerans: modelin hata payı)
    %5 < fark ≤ %10    -> 1  Biraz yüksek
    fark > %10         -> 2  Yüksek
"""
from __future__ import annotations

import numpy as np

from ml import config

SINIF_ADLARI = ["Uygun", "Biraz yüksek", "Yüksek"]
SINIF_KODLARI = ["uygun", "biraz_yuksek", "yuksek"]  # API ve arayüzde kullanılan sabit kodlar
_ONDALIK = 6  # 110/100-1 = 0.10000000000000009 gibi kayan nokta hatalarını eşikte temizler


def fiyat_farki_yuzde(ilan_fiyati, adil_kira) -> np.ndarray:
    fark = (np.asarray(ilan_fiyati, dtype=float) / np.asarray(adil_kira, dtype=float) - 1) * 100
    return np.round(fark, _ONDALIK)


def uyari_sinifi(ilan_fiyati, adil_kira) -> np.ndarray:
    fark = fiyat_farki_yuzde(ilan_fiyati, adil_kira)
    return np.where(fark <= config.UYARI_ESIGI_SARI, 0,
                    np.where(fark <= config.UYARI_ESIGI_KIRMIZI, 1, 2))


def uyari_mesaji(sinif: int, fark_yuzde: float) -> str:
    """Kullanıcıya gösterilecek kısa açıklama."""
    if sinif == 0:
        if fark_yuzde <= 0:
            return f"Fiyat, tahmini adil kiranın %{abs(fark_yuzde):.0f} altında."
        return "Fiyat, tahmini adil kiraya uygun (modelin hata payı içinde)."
    if sinif == 1:
        return f"Fiyat, tahmini adil kiranın %{fark_yuzde:.0f} üzerinde; pazarlık payı olabilir."
    return f"Fiyat, tahmini adil kiranın %{fark_yuzde:.0f} üzerinde; piyasa değerinin belirgin şekilde üstünde."
