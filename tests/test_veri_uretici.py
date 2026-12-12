"""Sentetik veri üreticinin testleri.

Çalıştırma: proje kökünde `pytest`
"""
import pandas as pd
import pytest

from ml import config
from ml.veri_uretici import (
    ODA_M2_ARALIGI,
    adil_kira_hesapla,
    bina_yasi_carpani,
    referans_yukle,
    veri_uret,
)


@pytest.fixture(scope="module")
def referans():
    return referans_yukle()


@pytest.fixture(scope="module")
def df(referans):
    return veri_uret(adet=3000, tohum=42, referans=referans)


# --- Yapı -----------------------------------------------------------------

def test_istenen_sayida_ilan_uretilir(df):
    assert len(df) == 3000


def test_sutunlar_beklenen_sirada(df):
    assert list(df.columns) == config.TUM_SUTUNLAR + config.SENTETIK_EK_SUTUNLAR


def test_bos_deger_yok(df):
    assert not df.isna().any().any()


def test_ilan_idleri_benzersiz(df):
    assert df["ilan_id"].is_unique


def test_gecersiz_adet_hata_verir():
    with pytest.raises(ValueError):
        veri_uret(adet=0)


# --- Tekrarlanabilirlik ---------------------------------------------------

def test_ayni_tohum_ayni_veri(referans):
    a = veri_uret(adet=200, tohum=7, referans=referans)
    b = veri_uret(adet=200, tohum=7, referans=referans)
    pd.testing.assert_frame_equal(a, b)


def test_farkli_tohum_farkli_veri(referans):
    a = veri_uret(adet=200, tohum=1, referans=referans)
    b = veri_uret(adet=200, tohum=2, referans=referans)
    assert not a.equals(b)


# --- Değerlerin geçerliliği -----------------------------------------------

def test_kategorik_degerler_gecerli(df):
    assert set(df["ev_tipi"]) <= set(config.EV_TIPLERI)
    assert set(df["oda_sayisi"]) <= set(config.ODA_SAYILARI)
    assert set(df["isitma"]) <= set(config.ISITMA_TIPLERI)


def test_ilce_kendi_iline_ait(df, referans):
    for il, grup in df.groupby("il"):
        gecerli_ilceler = set(referans["iller"][il]["ilceler"])
        assert set(grup["ilce"]) <= gecerli_ilceler


def test_iki_il_de_var(df):
    assert set(df["il"]) == {"Çanakkale", "İstanbul"}


def test_m2_oda_sayisiyla_uyumlu(df):
    for _, satir in df.iterrows():
        alt, ust = ODA_M2_ARALIGI[satir["oda_sayisi"]]
        if satir["ev_tipi"] == "Müstakil Ev":
            alt, ust = alt * 1.15, ust * 1.15
        assert alt - 1 <= satir["brut_m2"] <= ust + 1


def test_kat_bilgisi_tutarli(df):
    assert (df["bulundugu_kat"] >= -1).all()
    assert (df["bulundugu_kat"] <= df["toplam_kat"]).all()
    assert (df["toplam_kat"] >= 1).all()


def test_bina_yasi_aralikta(df):
    assert df["bina_yasi"].between(0, 60).all()
    assert (df.loc[df["ev_tipi"] == "Rezidans", "bina_yasi"] <= 10).all()


def test_ev_tipine_gore_asansor(df):
    assert df.loc[df["ev_tipi"] == "Rezidans", "asansor"].all()
    assert not df.loc[df["ev_tipi"] == "Müstakil Ev", "asansor"].any()


def test_alcak_binalarda_asansor_nadir(df):
    daire = df[df["ev_tipi"] == "Daire"]
    alcak = daire[daire["toplam_kat"] <= 3]["asansor"].mean()
    yuksek = daire[daire["toplam_kat"] >= 5]["asansor"].mean()
    assert alcak < 0.15 < 0.6 < yuksek


def test_kiralar_pozitif_ve_yuvarlak(df):
    assert (df["kira"] > 0).all()
    assert (df["kira"] % 250 == 0).all()


# --- Fiyat mantığı ----------------------------------------------------------

def test_fazla_fiyatli_orani_makul(df):
    oran = df["fazla_fiyatli"].mean()
    assert 0.12 <= oran <= 0.30


def test_fazla_fiyatli_etiketi_tutarli(df):
    beklenen = df["kira"] > df["adil_kira"] * 1.10
    assert (df["fazla_fiyatli"] == beklenen).all()


def test_il_ortalamalari_referansa_yakin(df, referans):
    """Üretilen m² kira medyanı, referans il ortalamasından en fazla %30 sapmalı."""
    for il, grup in df.groupby("il"):
        m2_kira = (grup["adil_kira"] / grup["brut_m2"]).median()
        hedef = referans["iller"][il]["il_ortalama_m2"]
        assert abs(m2_kira - hedef) / hedef < 0.30, f"{il}: {m2_kira:.0f} vs {hedef}"


def test_ilce_m2_kiralari_referansa_yakin(df, referans):
    """Yeterli ilanı olan her ilçede medyan m² kirası referanstan en fazla %10 sapmalı
    (sistematik sapma kontrolü)."""
    df = df.assign(m2_kira=df["adil_kira"] / df["brut_m2"])
    for (il, ilce), grup in df.groupby(["il", "ilce"]):
        if len(grup) < 60:
            continue
        hedef = referans["iller"][il]["ilceler"][ilce]
        sapma = abs(grup["m2_kira"].median() - hedef) / hedef
        assert sapma < 0.10, f"{ilce}: %{sapma * 100:.1f} sapma"


def test_pahali_ilce_daha_pahali(df):
    """Bakırköy (835 TL/m²) Esenyurt'tan (320 TL/m²) belirgin pahalı olmalı."""
    m2 = df.assign(m2_kira=df["adil_kira"] / df["brut_m2"]).groupby("ilce")["m2_kira"].median()
    assert m2["Bakırköy"] > 2 * m2["Esenyurt"]


def test_canakkale_merkez_en_cok_ilanli_ilce(df):
    canakkale = df[df["il"] == "Çanakkale"]
    assert canakkale["ilce"].value_counts().idxmax() == "Merkez"


# --- Çarpan fonksiyonları ---------------------------------------------------

def test_yeni_bina_eski_binadan_degerli():
    assert bina_yasi_carpani(2) > bina_yasi_carpani(15) > bina_yasi_carpani(40)


def test_ozellik_eklemek_fiyati_artirir():
    temel = {
        "ev_tipi": "Daire", "bina_yasi": 10, "bulundugu_kat": 2, "toplam_kat": 5,
        "isitma": "Kombi (Doğalgaz)", "brut_m2": 90, "asansor": False,
        "otopark": False, "esyali": False, "site_icerisinde": False, "balkon": False,
    }
    taban = adil_kira_hesapla(temel, 300)
    for ozellik in ["asansor", "otopark", "esyali", "site_icerisinde", "balkon"]:
        assert adil_kira_hesapla({**temel, ozellik: True}, 300) > taban, ozellik
