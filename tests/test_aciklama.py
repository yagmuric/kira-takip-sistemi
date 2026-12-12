"""'Neden bu fiyat?' açıklama modülünün testleri."""
import numpy as np
import pandas as pd
import pytest
import shap
from sklearn.base import clone

from ml import model_karsilastirma as mk
from ml import ozellikler as oz
from ml.aciklama import GRUPLAR, Aciklayici, deger_metni, grup_adi
from ml.veri_uretici import ESYALI_CARPANI, referans_yukle, veri_uret

SECILEN = "Doğrusal regresyon (log, Huber)"


@pytest.fixture(scope="module")
def veri() -> pd.DataFrame:
    return oz.ozellik_hazirla(veri_uret(adet=1200, tohum=21), referans_yukle())


@pytest.fixture(scope="module")
def model(veri):
    return clone(mk.modelleri_olustur()[SECILEN]).fit(veri, veri["kira"])


@pytest.fixture(scope="module")
def aciklayici(model, veri) -> Aciklayici:
    return Aciklayici(model, veri)


def test_her_donusturulmus_sutun_bir_gruba_ait(aciklayici):
    assert set(aciklayici.gruplar) == set(GRUPLAR)


def test_bilinmeyen_sutun_hata_verir():
    with pytest.raises(KeyError):
        grup_adi("say__olmayan_ozellik")


def test_katkilar_tahmini_tam_olarak_verir(model, aciklayici, veri):
    """baz × exp(Σφ) modelin tahminine eşit olmalı (SHAP'ın toplamsallık özelliği)."""
    phi = aciklayici.shap_degerleri(veri)
    yeniden = np.exp(aciklayici.baz_log + phi.sum(axis=1))
    np.testing.assert_allclose(yeniden, model.predict(veri), rtol=1e-10)


def test_tl_katkilari_toplami_tutarli(model, aciklayici, veri):
    ilan = veri.iloc[[7]]
    ac = aciklayici.acikla(ilan)
    assert ac.baz_tl + sum(k.tl for k in ac.katkilar) == pytest.approx(ac.tahmin_tl, rel=1e-10)
    assert ac.tahmin_tl == pytest.approx(model.predict(ilan)[0], rel=1e-10)


def test_katkilar_buyukten_kucuge_sirali(aciklayici, veri):
    ac = aciklayici.acikla(veri.iloc[[3]])
    mutlak = [abs(k.log_katki) for k in ac.katkilar]
    assert mutlak == sorted(mutlak, reverse=True)
    # İlçe başlangıcında konum sabit olduğu için listede yer almaz
    assert {k.grup for k in ac.katkilar} == set(GRUPLAR) - {"Konum"}


def test_genel_baslangicta_konum_katkisi_vardir(model, aciklayici, veri):
    ilan = veri.iloc[[3]]
    ac = aciklayici.acikla(ilan, baz="genel")
    assert {k.grup for k in ac.katkilar} == set(GRUPLAR)
    assert ac.baz_tl == pytest.approx(np.exp(aciklayici.baz_log))
    assert ac.tahmin_tl == pytest.approx(model.predict(ilan)[0], rel=1e-10)


def test_ilce_baslangici_ilcedeki_ilanlarin_ortalamasi(aciklayici, veri):
    # En kalabalık ilçeden bir ilan (yedek tanım devreye girmesin)
    il, ilce = veri.groupby(["il", "ilce"]).size().idxmax()
    ilan = veri[(veri["il"] == il) & (veri["ilce"] == ilce)].iloc[[0]]
    ac = aciklayici.acikla(ilan)
    ayni_ilce = veri[(veri["il"] == ilan["il"].iloc[0]) & (veri["ilce"] == ilan["ilce"].iloc[0])]
    beklenen = np.exp(aciklayici.sabit + aciklayici._donustur(ayni_ilce).mean(axis=0) @ aciklayici.katsayilar)
    assert ac.baz_tl == pytest.approx(beklenen, rel=1e-10)
    assert ilan["ilce"].iloc[0] in ac.baz_etiketi


def test_az_ilanli_ilcede_yedek_baslangic(model, veri):
    # Arka planda hedef ilçeden yalnızca 1 ilan bırak -> yedek tanım kullanılmalı
    hedef = veri.iloc[0]
    diger = veri[~((veri["il"] == hedef["il"]) & (veri["ilce"] == hedef["ilce"]))]
    a = Aciklayici(model, pd.concat([diger, veri.iloc[[0]]]))
    ac = a.acikla(veri.iloc[[0]])
    assert "ortalama özellikli ev" in ac.baz_etiketi
    assert ac.baz_tl + sum(k.tl for k in ac.katkilar) == pytest.approx(ac.tahmin_tl, rel=1e-10)
    assert ac.tahmin_tl == pytest.approx(model.predict(veri.iloc[[0]])[0], rel=1e-10)


def test_gecersiz_baz_reddedilir(aciklayici, veri):
    with pytest.raises(ValueError):
        aciklayici.acikla(veri.iloc[[0]], baz="il")


def test_shap_kutuphanesiyle_ayni(model, aciklayici, veri):
    """Kendi hesabımız SHAP kütüphanesinin LinearExplainer sonucuyla aynı olmalı."""
    on, dogrusal = model.regressor_.named_steps["on"], model.regressor_.named_steps["model"]
    X = on.transform(veri)
    X = X.toarray() if hasattr(X, "toarray") else np.asarray(X)
    maske = shap.maskers.Independent(X, max_samples=len(X))
    kutuphane = shap.LinearExplainer((dogrusal.coef_, dogrusal.intercept_), maske).shap_values(X[:100])
    bizim = (X[:100] - aciklayici.ortalama) * aciklayici.katsayilar
    np.testing.assert_allclose(kutuphane, bizim, atol=1e-8)


def test_esyali_ve_esyasiz_ayni_ev_farki_gercek_carpana_yakin(model, veri):
    ilan = veri[veri["esyali"] == 0].iloc[[0]].copy()
    esyali = ilan.assign(esyali=1)
    oran = model.predict(esyali)[0] / model.predict(ilan)[0]
    assert oran == pytest.approx(ESYALI_CARPANI, abs=0.03)


def test_series_ile_de_calisir(aciklayici, veri):
    a = aciklayici.acikla(veri.iloc[5])
    b = aciklayici.acikla(veri.iloc[[5]])
    assert a.tahmin_tl == pytest.approx(b.tahmin_tl)


def test_birden_fazla_ilan_reddedilir(aciklayici, veri):
    with pytest.raises(ValueError):
        aciklayici.acikla(veri.iloc[:2])


@pytest.mark.parametrize("grup,degisiklik,beklenen", [
    ("Kat", {"bulundugu_kat": -1, "toplam_kat": 4}, "Bodrum kat (4 katlı bina)"),
    ("Kat", {"bulundugu_kat": 0, "toplam_kat": 2}, "Zemin kat (2 katlı bina)"),
    ("Bina yaşı", {"bina_yasi": 0}, "Sıfır bina"),
    ("Eşya", {"esyali": 1}, "Eşyalı"),
    ("Asansör", {"asansor": 0}, "Asansörsüz"),
])
def test_deger_metinleri(veri, grup, degisiklik, beklenen):
    satir = veri.iloc[0].copy()
    for k, v in degisiklik.items():
        satir[k] = v
    assert deger_metni(grup, satir) == beklenen
