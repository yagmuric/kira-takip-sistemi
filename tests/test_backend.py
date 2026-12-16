"""FastAPI backend testleri.

Gerçek model / veritabanı dosyalarına dokunmaz: her test oturumunda geçici klasörde küçük bir
sentetik veri üretilir, seçilen model eğitilip kaydedilir ve boş bir SQLite veritabanıyla başlanır.
"""
import json

import joblib
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sklearn.base import clone

from backend.ayarlar import Ayarlar
from backend.main import tr_sirala, uygulama_olustur
from backend import veritabani as vt
from ml import config
from ml import model_karsilastirma as mk
from ml import ozellikler as oz
from ml.veri_uretici import referans_yukle, veri_uret

ORNEK = {
    "il": "Çanakkale", "ilce": "Merkez", "ev_tipi": "Daire", "oda_sayisi": "2+1", "brut_m2": 95,
    "bina_yasi": 8, "bulundugu_kat": 2, "toplam_kat": 5, "asansor": True, "otopark": False,
    "esyali": False, "site_icerisinde": False, "balkon": True, "isitma": "Kombi (Doğalgaz)",
}


@pytest.fixture(scope="module")
def ortam(tmp_path_factory):
    klasor = tmp_path_factory.mktemp("backend")
    veri = veri_uret(adet=1500, tohum=5)
    veri_yolu = klasor / "ilanlar.csv"
    veri.to_csv(veri_yolu, index=False, encoding="utf-8-sig")
    hazir = oz.ozellik_hazirla(veri, referans_yukle())
    model = clone(mk.modelleri_olustur()["Doğrusal regresyon (log, Huber)"]).fit(hazir, hazir["kira"])
    model_yolu = klasor / "kira_modeli.joblib"
    joblib.dump(model, model_yolu)
    (klasor / "kira_modeli_bilgi.json").write_text(json.dumps({
        "model": "Doğrusal regresyon (log, Huber)", "egitim_tarihi": "test", "egitim_ilan_sayisi": 1500,
        "test_metrikleri": {"MAPE_adil": 6.5}}), encoding="utf-8")
    ayarlar = Ayarlar(veritabani=klasor / "kira.db", model=model_yolu, kaynak_veri=veri_yolu, gercek_veri=None)
    return {"ayarlar": ayarlar, "veri": veri, "model": model}


@pytest.fixture(scope="module")
def istemci(ortam):
    with TestClient(uygulama_olustur(ortam["ayarlar"])) as c:
        yield c


# --- Sağlık / seçenekler ----------------------------------------------------------
def test_saglik(istemci, ortam):
    r = istemci.get("/saglik").json()
    assert r["durum"] == "hazir"
    assert r["ilan_sayisi"] == len(ortam["veri"])
    assert sum(r["uyari_dagilimi"].values()) == len(ortam["veri"])
    assert r["hata_payi_yuzde"] == 6.5


def test_secenekler(istemci):
    r = istemci.get("/secenekler").json()
    assert set(r["iller"]) == {"Çanakkale", "İstanbul"}
    assert len(r["iller"]["Çanakkale"]) == 9 and len(r["iller"]["İstanbul"]) == 38
    assert r["ev_tipleri"] == config.EV_TIPLERI
    assert r["uyari_esikleri"] == {"sari": config.UYARI_ESIGI_SARI, "kirmizi": config.UYARI_ESIGI_KIRMIZI}
    assert "firsat" in r["siralamalar"]


def test_turkce_siralama():
    assert sorted(["Şile", "Sarıyer", "Çatalca", "Beşiktaş", "Üsküdar", "Ümraniye", "Esenler"], key=tr_sirala) == \
        ["Beşiktaş", "Çatalca", "Esenler", "Sarıyer", "Şile", "Ümraniye", "Üsküdar"]


# --- İlan listesi --------------------------------------------------------------------
def test_varsayilan_liste_sayfali(istemci, ortam):
    r = istemci.get("/ilanlar").json()
    assert r["toplam"] == len(ortam["veri"])
    assert len(r["ilanlar"]) == 20 and r["sayfa_sayisi"] == 75
    ikinci = istemci.get("/ilanlar", params={"sayfa": 2}).json()
    assert {i["ilan_id"] for i in r["ilanlar"]}.isdisjoint({i["ilan_id"] for i in ikinci["ilanlar"]})


def test_filtreler_birlikte_calisir(istemci, ortam):
    params = {"il": "Çanakkale", "oda_sayisi": ["1+1", "2+1"], "max_kira": 30000, "esyali": True,
              "sayfa_boyutu": 100}
    r = istemci.get("/ilanlar", params=params).json()
    v = ortam["veri"]
    beklenen = v[(v["il"] == "Çanakkale") & v["oda_sayisi"].isin(["1+1", "2+1"]) & (v["kira"] <= 30000) & v["esyali"]]
    assert r["toplam"] == len(beklenen)
    for i in r["ilanlar"]:
        assert i["il"] == "Çanakkale" and i["oda_sayisi"] in {"1+1", "2+1"}
        assert i["kira"] <= 30000 and i["esyali"] is True


def test_uyari_filtresi_ve_siralama(istemci):
    r = istemci.get("/ilanlar", params={"uyari": "yuksek", "siralama": "pahali", "sayfa_boyutu": 50}).json()
    farklar = [i["uyari"]["fark_yuzde"] for i in r["ilanlar"]]
    assert r["toplam"] > 0
    assert all(i["uyari"]["kod"] == "yuksek" for i in r["ilanlar"])
    assert all(f > config.UYARI_ESIGI_KIRMIZI for f in farklar)
    assert farklar == sorted(farklar, reverse=True)


def test_fiyat_siralamasi(istemci):
    r = istemci.get("/ilanlar", params={"siralama": "fiyat_artan", "sayfa_boyutu": 30}).json()
    fiyatlar = [i["kira"] for i in r["ilanlar"]]
    assert fiyatlar == sorted(fiyatlar)


@pytest.mark.parametrize("params", [
    {"siralama": "rastgele"}, {"uyari": "kirmizi"}, {"oda_sayisi": "6+1"}, {"sayfa": 0}, {"sayfa_boyutu": 500},
    {"siralama": "kira; DROP TABLE ilanlar"},
])
def test_gecersiz_parametreler_reddedilir(istemci, params):
    assert istemci.get("/ilanlar", params=params).status_code == 422


def test_sql_enjeksiyonu_zararsiz(istemci, ortam):
    r = istemci.get("/ilanlar", params={"il": "Çanakkale' OR '1'='1"})
    assert r.status_code == 200 and r.json()["toplam"] == 0
    assert istemci.get("/saglik").json()["ilan_sayisi"] == len(ortam["veri"])


def test_gercek_adil_kira_disari_verilmez(istemci):
    metin = istemci.get("/ilanlar").text + istemci.get("/ilanlar/1").text
    assert "fazla_fiyatli" not in metin
    assert '"adil_kira"' not in metin


# --- İlan detayı -----------------------------------------------------------------------
def test_ilan_detayi_aciklama_tutarli(istemci, ortam):
    r = istemci.get("/ilanlar/1").json()
    ac = r["aciklama"]
    assert r["ilce"] in ac["baslangic_etiketi"]
    assert all(k["grup"] != "Konum" for k in ac["katkilar"])
    toplam = ac["baslangic_tl"] + sum(k["tl"] for k in ac["katkilar"])
    assert toplam == pytest.approx(r["tahmini_adil_kira"], abs=60)  # TL yuvarlama payı
    assert r["alt_sinir"] < r["tahmini_adil_kira"] < r["ust_sinir"]


def test_olmayan_ilan_404(istemci):
    assert istemci.get("/ilanlar/999999").status_code == 404


# --- Tahmin ------------------------------------------------------------------------------
def test_tahmin_model_ile_ayni(istemci, ortam):
    r = istemci.post("/tahmin", json=ORNEK)
    assert r.status_code == 200
    beklenen = ortam["model"].predict(oz.ozellik_hazirla(pd.DataFrame([ORNEK]), referans_yukle()))[0]
    assert r.json()["tahmini_adil_kira"] == pytest.approx(beklenen, abs=25)
    assert r.json()["uyari"] is None


@pytest.mark.parametrize("carpan,kod", [(0.9, "uygun"), (1.04, "uygun"), (1.08, "biraz_yuksek"), (1.3, "yuksek")])
def test_tahmin_uyari_siniflari(istemci, carpan, kod):
    adil = istemci.post("/tahmin", json=ORNEK).json()["tahmini_adil_kira"]
    r = istemci.post("/tahmin", json={**ORNEK, "kira": int(adil * carpan)}).json()
    assert r["uyari"]["kod"] == kod


@pytest.mark.parametrize("degisiklik", [
    {"ilce": "Kadıköy"},                       # İstanbul ilçesi, Çanakkale ile
    {"oda_sayisi": "7+2"},
    {"brut_m2": 5},
    {"bulundugu_kat": 6, "toplam_kat": 5},     # kat > toplam kat
    {"isitma": "Şömine"},
    {"kira": -100},
])
def test_gecersiz_tahmin_istekleri(istemci, degisiklik):
    assert istemci.post("/tahmin", json={**ORNEK, **degisiklik}).status_code == 422


# --- Veritabanı yaşam döngüsü ---------------------------------------------------------------
def test_ikinci_acilista_yeniden_yuklenmez(ortam, istemci):
    with TestClient(uygulama_olustur(ortam["ayarlar"])) as c:
        assert c.app.state.veritabani_islemi == "hazir"


def test_model_degisince_tahminler_yenilenir(ortam, istemci):
    baglanti = vt.baglan(ortam["ayarlar"].veritabani)
    baglanti.execute("UPDATE meta SET deger = 'eski-model' WHERE anahtar = 'model_surumu'")
    baglanti.commit()
    baglanti.close()
    with TestClient(uygulama_olustur(ortam["ayarlar"])) as c:
        assert c.app.state.veritabani_islemi == "yenilendi"
        assert c.get("/saglik").json()["ilan_sayisi"] == len(ortam["veri"])
