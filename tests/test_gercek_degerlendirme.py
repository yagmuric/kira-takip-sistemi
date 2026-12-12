"""Gerçek ilan değerlendirmesinin hesap testleri (eğitilmiş model gerekmez)."""
import pandas as pd
import pytest

from ml.gercek_degerlendirme import degerlendir, ilce_ozeti, ozet
from ml.veri_uretici import referans_yukle


class SabitModel:
    """Her ilana aynı tahmini veren sahte model."""

    def __init__(self, deger):
        self.deger = deger

    def predict(self, X):
        return [self.deger] * len(X)


def _ilan(ilce="Merkez", kira=22000, m2=100):
    return {"il": "Çanakkale", "ilce": ilce, "ev_tipi": "Daire", "oda_sayisi": "2+1", "brut_m2": m2,
            "bina_yasi": 10, "bulundugu_kat": 2, "toplam_kat": 5, "asansor": True, "otopark": False,
            "esyali": False, "site_icerisinde": False, "balkon": True, "isitma": "Kombi (Doğalgaz)",
            "kira": kira}


@pytest.fixture(scope="module")
def referans():
    return referans_yukle()


def test_fark_uyari_ve_naif(referans):
    df = degerlendir(pd.DataFrame([_ilan(kira=22000), _ilan(kira=20000)]), SabitModel(20000), referans)
    assert df["fark_yuzde"].round(6).tolist() == [10.0, 0.0]
    assert df["uyari"].tolist() == ["Biraz yüksek", "Uygun"]  # tam %10 kırmızı değildir
    ref = referans["iller"]["Çanakkale"]["ilceler"]["Merkez"]
    assert df["naif_tahmin"].iloc[0] == ref * 100


def test_ozet_ve_ilce_tablosu(referans):
    ilanlar = pd.DataFrame([_ilan("Merkez", 18000), _ilan("Merkez", 22000), _ilan("Biga", 30000)])
    df = degerlendir(ilanlar, SabitModel(20000), referans)
    s = ozet(df)
    assert s["ilan_sayisi"] == 3
    assert s["MdAPE_ilan_model"] == pytest.approx(100 / 9, rel=1e-6)  # 2000/18000
    t = ilce_ozeti(df)
    assert t.loc["Biga", "medyan_fark_yuzde"] == 50.0
    assert t.loc["Merkez", "model_yuksek_tahmin_orani"] == 50.0
