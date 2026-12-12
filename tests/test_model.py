"""Özellik hazırlama ve model karşılaştırma testleri."""
import numpy as np
import pandas as pd
import pytest
from sklearn.base import clone
from sklearn.model_selection import train_test_split

from ml import model_karsilastirma as mk
from ml import ozellikler as oz
from ml.veri_uretici import referans_yukle, veri_uret


@pytest.fixture(scope="module")
def referans():
    return referans_yukle()


@pytest.fixture(scope="module")
def veri(referans) -> pd.DataFrame:
    return oz.ozellik_hazirla(veri_uret(adet=1500, tohum=11), referans)


@pytest.fixture(scope="module")
def bolunmus(veri):
    return train_test_split(veri, test_size=0.25, stratify=veri["il"], random_state=0)


# --- Özellikler ---------------------------------------------------------------
def test_ozellikler_eksiksiz(veri):
    gerekli = set(oz.AGAC_SAYISAL + oz.KATEGORIK_SUTUNLAR + oz.DOGRUSAL_LOG_SAYISAL + ["yas_grubu"])
    assert gerekli <= set(veri.columns)
    assert veri[list(gerekli)].notna().all().all()


def test_oda_numarasi_sirali():
    assert [oz.ODA_NUMARASI[o] for o in ["1+0", "1+1", "2+1", "3+1", "4+1"]] == [1, 2, 3, 4, 5]


def test_kat_bayraklari(referans):
    ilan = veri_uret(adet=1, tohum=1).assign(bulundugu_kat=[5], toplam_kat=[5], ev_tipi=["Daire"])
    sonuc = oz.ozellik_hazirla(ilan, referans).iloc[0]
    assert (sonuc["kat_en_ust"], sonuc["kat_zemin"], sonuc["kat_bodrum"]) == (1, 0, 0)


def test_bilinmeyen_ilce_hata_verir(referans):
    ilan = veri_uret(adet=1, tohum=1).assign(ilce=["Olmayanİlçe"])
    with pytest.raises(ValueError, match="Referansta olmayan"):
        oz.ozellik_hazirla(ilan, referans)


def test_ham_veri_degismez(referans):
    ham = veri_uret(adet=20, tohum=2)
    kopya = ham.copy()
    oz.ozellik_hazirla(ham, referans)
    pd.testing.assert_frame_equal(ham, kopya)


# --- Metrikler ------------------------------------------------------------------
def test_uyari_sinifi_esikleri():
    # 🟢 ≤ %5 (tolerans), 🟡 %5–10, 🔴 > %10; eşik değerleri alt sınıfa aittir
    kira = np.array([90, 100, 105, 106, 110, 111, 150])
    assert mk.uyari_sinifi(kira, np.full(7, 100.0)).tolist() == [0, 0, 0, 1, 1, 2, 2]


def test_adil_kirayi_bilen_tahmin_mukemmel_skor_alir(veri):
    m = mk.metrikler(veri, veri["adil_kira"].to_numpy())
    assert m["MAPE_adil"] == pytest.approx(0, abs=1e-9)
    assert m["sapma_adil"] == pytest.approx(0, abs=1e-9)
    assert m["sinif_dogrulugu"] == pytest.approx(1.0)
    assert m["F1"] > 0.99  # yuvarlama farkı payı


def test_gecersiz_tahminler_metrigi_bozmaz(veri):
    m = mk.metrikler(veri, np.full(len(veri), -500.0))
    assert all(np.isfinite(v) for v in m.values())


# --- Modeller --------------------------------------------------------------------
def test_naif_taban_ilce_orantili(bolunmus):
    egitim, test = bolunmus
    model = mk.NaifTaban().fit(egitim, egitim["kira"])
    tahmin = model.predict(test)
    oran = tahmin / (test["ilce_ref_m2"] * test["brut_m2"])
    assert np.allclose(oran, model.katsayi_)


def test_secilen_model_naif_tabandan_iyi(bolunmus):
    egitim, test = bolunmus
    modeller = mk.modelleri_olustur()
    sonuc = {}
    for ad in ["Naif taban (ilçe m² × m²)", "Doğrusal regresyon (log, Huber)"]:
        m = clone(modeller[ad]).fit(egitim, egitim["kira"])
        sonuc[ad] = mk.metrikler(test, m.predict(test))
    huber, naif = sonuc["Doğrusal regresyon (log, Huber)"], sonuc["Naif taban (ilçe m² × m²)"]
    assert huber["MAPE_adil"] < naif["MAPE_adil"] * 0.7
    assert huber["F1"] > naif["F1"]
    assert huber["MAPE_adil"] < 10


def test_tum_modeller_egitilir_ve_pozitif_tahmin_uretir(bolunmus):
    egitim, test = bolunmus
    for ad, model in mk.modelleri_olustur().items():
        if ad == "Doğrusal regresyon (ham)":
            continue  # ham doğrusal model negatif tahmin üretebilir (bilinen zayıflık)
        tahmin = clone(model).fit(egitim, egitim["kira"]).predict(test)
        assert len(tahmin) == len(test) and (tahmin > 0).all(), ad


def test_gurultusuz_formul_adil_kiraya_yakin(veri, referans):
    tahmin = mk.teorik_ust_sinir(veri, referans)
    # Kalan fark yalnızca ~%7'lik gizli kalite gürültüsü olmalı
    assert np.mean(np.abs(tahmin / veri["adil_kira"] - 1)) < 0.08
