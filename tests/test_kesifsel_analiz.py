"""Keşifsel analiz yardımcı fonksiyonlarının testleri."""
import pandas as pd
import pytest

from ml import kesifsel_analiz as eda
from ml.veri_uretici import referans_yukle, veri_uret


@pytest.fixture(scope="module")
def hazir_veri() -> pd.DataFrame:
    return eda.veri_hazirla(veri_uret(adet=1500, tohum=3), referans_yukle())


def test_turetilen_sutunlar_eklenir(hazir_veri):
    for s in ["m2_kira", "ilce_ref_m2", "goreli_m2_kira", "fiyat_farki_yuzde", "yas_grubu"]:
        assert s in hazir_veri.columns
    assert hazir_veri[["m2_kira", "goreli_m2_kira", "fiyat_farki_yuzde"]].notna().all().all()


def test_her_bina_yasi_bir_gruba_duser(hazir_veri):
    assert hazir_veri["yas_grubu"].notna().all()


def test_goreli_m2_kira_ilce_ortalamasi_civarinda(hazir_veri):
    # Normalizasyon sayesinde göreli m² kira medyanı 1'e yakın olmalı (ilan fiyatı biraz şişik)
    assert 0.95 < hazir_veri["goreli_m2_kira"].median() < 1.10


def test_fiyat_farki_etiketle_tutarli(hazir_veri):
    # fazla_fiyatli etiketi, fiyat farkı > %10 olan ilanlarla (yuvarlama payı hariç) örtüşmeli
    tahmin = hazir_veri["fiyat_farki_yuzde"] > 10
    assert (tahmin == hazir_veri["fazla_fiyatli"]).mean() > 0.99


def test_ozellik_etkisi_tablosu(hazir_veri):
    tablo = eda.ozellik_etkisi_tablosu(hazir_veri)
    assert len(tablo) == len(eda.IL_SIRASI) * len(eda.OZELLIK_ADLARI)
    # Asansör ve site içi her iki ilde de m² kirayı artırmalı
    for ad in ["Asansör", "Site içi"]:
        assert (tablo.loc[tablo["ozellik"] == ad, "goreli_fark_yuzde"] > 0).all()


def test_tl_bicimi():
    assert eda.tl(12500) == "12.500"
    assert eda.tl(1250000.4) == "1.250.000"
