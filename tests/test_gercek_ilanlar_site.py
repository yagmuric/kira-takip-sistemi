"""Gerçek ilanların sitede gösterilmesi: kaynak sütunu, numara gizleme, filtre ve yeniden yükleme."""
import json

import joblib
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sklearn.base import clone

from backend import veritabani as vt
from backend.ayarlar import Ayarlar
from backend.main import uygulama_olustur
from ml import config
from ml import model_karsilastirma as mk
from ml import ozellikler as oz
from ml.veri_uretici import referans_yukle, veri_uret

SITE_ILAN_NOLARI = [1356290518, 1356231203, 1345967189]  # kaynak sitedeki numaralar: dışarı verilmemeli


@pytest.fixture(scope="module")
def ortam(tmp_path_factory):
    klasor = tmp_path_factory.mktemp("gercek_site")
    veri = veri_uret(adet=300, tohum=11)
    veri_yolu = klasor / "ilanlar.csv"
    veri.to_csv(veri_yolu, index=False, encoding="utf-8-sig")
    hazir = oz.ozellik_hazirla(veri, referans_yukle())
    model = clone(mk.modelleri_olustur()["Doğrusal regresyon (log, Huber)"]).fit(hazir, hazir["kira"])
    joblib.dump(model, klasor / "kira_modeli.joblib")
    (klasor / "kira_modeli_bilgi.json").write_text(json.dumps({
        "model": "Doğrusal regresyon (log, Huber)", "egitim_tarihi": "test", "egitim_ilan_sayisi": 300,
        "test_metrikleri": {"MAPE_adil": 6.5}}), encoding="utf-8")

    gercek = veri[veri["il"] == "Çanakkale"].head(3)[config.TUM_SUTUNLAR].copy()
    gercek["ilan_id"] = SITE_ILAN_NOLARI
    gercek["kaynak_site"] = "sahibinden"
    gercek_yolu = klasor / "gercek_ilanlar.csv"
    gercek.to_csv(gercek_yolu, index=False, encoding="utf-8-sig")

    ayarlar = Ayarlar(veritabani=klasor / "kira.db", model=klasor / "kira_modeli.joblib",
                      kaynak_veri=veri_yolu, gercek_veri=gercek_yolu)
    return {"ayarlar": ayarlar, "veri": veri, "gercek": gercek, "gercek_yolu": gercek_yolu}


@pytest.fixture(scope="module")
def istemci(ortam):
    with TestClient(uygulama_olustur(ortam["ayarlar"])) as c:
        yield c


def test_iki_kaynak_birlikte_yuklenir(istemci, ortam):
    saglik = istemci.get("/saglik").json()
    assert saglik["kaynak_dagilimi"] == {"sentetik": 300, "gercek": 3}
    assert saglik["ilan_sayisi"] == 303
    assert istemci.get("/secenekler").json()["kaynak_sayilari"] == {"gercek": 3, "sentetik": 300}


def test_varsayilan_siralamada_gercek_ilanlar_once(istemci):
    ilanlar = istemci.get("/ilanlar", params={"sayfa_boyutu": 5}).json()["ilanlar"]
    assert [i["kaynak"] for i in ilanlar] == ["gercek"] * 3 + ["sentetik"] * 2


def test_kaynak_filtresi(istemci):
    r = istemci.get("/ilanlar", params={"kaynak": "gercek"}).json()
    assert r["toplam"] == 3 and {i["kaynak"] for i in r["ilanlar"]} == {"gercek"}
    assert istemci.get("/ilanlar", params={"kaynak": "sentetik"}).json()["toplam"] == 300
    assert istemci.get("/ilanlar", params={"kaynak": "baska"}).status_code == 422


def test_kaynak_sitedeki_ilan_numarasi_disari_verilmez(istemci):
    ilanlar = istemci.get("/ilanlar", params={"kaynak": "gercek"}).json()["ilanlar"]
    numaralar = [i["ilan_id"] for i in ilanlar]
    assert numaralar == [vt.GERCEK_ILAN_NO_BASLANGICI + k for k in range(3)]
    for no in SITE_ILAN_NOLARI:
        assert istemci.get(f"/ilanlar/{no}").status_code == 404
        assert str(no) not in istemci.get("/ilanlar", params={"kaynak": "gercek"}).text


def test_gercek_ilan_detayi_ve_tahmini(istemci, ortam):
    detay = istemci.get(f"/ilanlar/{vt.GERCEK_ILAN_NO_BASLANGICI}").json()
    ilk = ortam["gercek"].iloc[0]
    assert detay["kaynak"] == "gercek" and detay["kira"] == ilk["kira"] and detay["brut_m2"] == ilk["brut_m2"]
    # Sitede gösterilen tahmin, aynı evin /tahmin sonucuyla aynıdır
    istek = {k: (v.item() if hasattr(v, "item") else v) for k, v in ilk[config.OZELLIK_SUTUNLARI].items()}
    assert istemci.post("/tahmin", json=istek).json()["tahmini_adil_kira"] == detay["tahmini_adil_kira"]
    assert detay["aciklama"]["katkilar"]


def test_gercek_ilan_dosyasi_degisince_yeniden_yuklenir(ortam):
    yol = ortam["gercek_yolu"]
    onceki = yol.read_bytes()
    try:
        eklenmis = pd.concat([ortam["gercek"], ortam["gercek"].head(1)], ignore_index=True)
        eklenmis.to_csv(yol, index=False, encoding="utf-8-sig")
        with TestClient(uygulama_olustur(ortam["ayarlar"])) as c:
            assert c.get("/saglik").json()["kaynak_dagilimi"]["gercek"] == 4
            assert c.app.state.veritabani_islemi == "yenilendi"
        with TestClient(uygulama_olustur(ortam["ayarlar"])) as c:  # değişiklik yoksa yeniden kurulmaz
            assert c.app.state.veritabani_islemi == "hazir"
    finally:
        yol.write_bytes(onceki)


def test_gercek_ilan_dosyasi_yoksa_yalnizca_sentetik(ortam, tmp_path):
    ayarlar = Ayarlar(veritabani=tmp_path / "kira.db", model=ortam["ayarlar"].model,
                      kaynak_veri=ortam["ayarlar"].kaynak_veri, gercek_veri=tmp_path / "yok.csv")
    with TestClient(uygulama_olustur(ayarlar)) as c:
        assert c.get("/saglik").json()["kaynak_dagilimi"] == {"sentetik": 300}


def test_eski_semadaki_veritabani_yenilenir(ortam, tmp_path):
    import sqlite3
    db = tmp_path / "kira.db"
    with sqlite3.connect(db) as b:
        b.execute("CREATE TABLE ilanlar (ilan_id INTEGER PRIMARY KEY, il TEXT)")
        b.execute("INSERT INTO ilanlar VALUES (1, 'x')")
    ayarlar = Ayarlar(veritabani=db, model=ortam["ayarlar"].model, kaynak_veri=ortam["ayarlar"].kaynak_veri,
                      gercek_veri=ortam["gercek_yolu"])
    with TestClient(uygulama_olustur(ayarlar)) as c:
        assert c.get("/saglik").json()["ilan_sayisi"] == 303
