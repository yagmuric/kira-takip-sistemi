"""Canlı ortam sunucusu: API /api altında, arayüz dosyaları ve React yönlendirme geri dönüşü."""
import json

import joblib
import pytest
from fastapi.testclient import TestClient
from sklearn.base import clone

from backend.ayarlar import Ayarlar
from backend.main import uygulama_olustur
from backend.sunucu import sunucu_olustur
from ml import model_karsilastirma as mk
from ml import ozellikler as oz
from ml.veri_uretici import referans_yukle, veri_uret


@pytest.fixture(scope="module")
def ayarlar(tmp_path_factory):
    klasor = tmp_path_factory.mktemp("sunucu")
    veri = veri_uret(adet=300, tohum=7)
    veri_yolu = klasor / "ilanlar.csv"
    veri.to_csv(veri_yolu, index=False, encoding="utf-8-sig")
    hazir = oz.ozellik_hazirla(veri, referans_yukle())
    model = clone(mk.modelleri_olustur()["Doğrusal regresyon (log, Huber)"]).fit(hazir, hazir["kira"])
    joblib.dump(model, klasor / "kira_modeli.joblib")
    (klasor / "kira_modeli_bilgi.json").write_text(json.dumps({
        "model": "Doğrusal regresyon (log, Huber)", "egitim_tarihi": "test", "egitim_ilan_sayisi": 300,
        "test_metrikleri": {"MAPE_adil": 6.5}}), encoding="utf-8")
    return Ayarlar(veritabani=klasor / "kira.db", model=klasor / "kira_modeli.joblib", kaynak_veri=veri_yolu,
                   gercek_veri=None)


def _arayuz(tmp_path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<html>arayuz</html>", encoding="utf-8")
    (tmp_path / "assets" / "uygulama.js").write_text("console.log(1)", encoding="utf-8")
    (tmp_path / "sw.js").write_text("// sw", encoding="utf-8")
    return tmp_path


def test_api_ve_arayuz_tek_adresten(tmp_path, ayarlar):
    app = sunucu_olustur(_arayuz(tmp_path), uygulama_olustur(ayarlar))
    with TestClient(app) as c:
        assert c.get("/api/saglik").json()["durum"] == "hazir"
        assert c.get("/").text == "<html>arayuz</html>"
        assert "console.log" in c.get("/assets/uygulama.js").text
        assert c.get("/sw.js").text == "// sw"
        # React yönlendiricisinin yolları doğrudan açılınca index.html döner
        assert c.get("/ilan/12").text == "<html>arayuz</html>"
        assert c.get("/fiyat-kontrol").text == "<html>arayuz</html>"


def test_arayuz_klasoru_disina_cikilamaz(tmp_path, ayarlar):
    (tmp_path / "gizli.txt").write_text("gizli", encoding="utf-8")
    arayuz = tmp_path / "dist"
    arayuz.mkdir()
    app = sunucu_olustur(_arayuz(arayuz), uygulama_olustur(ayarlar))
    with TestClient(app) as c:
        assert "gizli" not in c.get("/..%2Fgizli.txt").text


def test_arayuz_yoksa_aciklayici_mesaj(tmp_path, ayarlar):
    app = sunucu_olustur(tmp_path, uygulama_olustur(ayarlar))
    with TestClient(app) as c:
        assert "npm run build" in c.get("/").json()["hata"]
        assert c.get("/api/saglik").status_code == 200
