"""İlan metni dönüştürücünün testleri.

Örnek metin, ilan sitesinden kopyalanan bir ilanın biçimini izler; satıcı
bilgileri çıkarılmıştır.
"""
import json

import pytest

from ml import config
from ml.ilan_ayristir import (
    AyristirmaHatasi,
    bina_yasi_cevir,
    ilan_ayristir,
    isitma_cevir,
    kat_cevir,
    metinleri_ayristir,
    oda_cevir,
)

ORNEK = """\
35.000 TL
Çanakkale / Merkez / Barbaros Mh.
İlan No1331733268
İlan Tarihi09 Aralık 2026
Emlak TipiKiralık Daire
m² (Brüt)150
m² (Net)130
Oda Sayısı3+1
Bina Yaşı21-25 arası
Kat Sayısı5
Bulunduğu Kat5
IsıtmaMerkezi (Pay Ölçer)
Banyo Sayısı1
BalkonVar
AsansörVar
OtoparkAçık Otopark
EşyalıHayır
Site İçerisindeEvet
Aidat (TL)1.000
Açıklama
Deniz manzaralı 3+1 daire.
"""


@pytest.fixture(scope="module")
def referans():
    return json.loads(config.REFERANS_DOSYASI.read_text(encoding="utf-8"))


def test_ornek_ilan_dogru_cevrilir(referans):
    satir = ilan_ayristir(ORNEK, referans)
    assert satir == {
        "ilan_id": 1331733268, "il": "Çanakkale", "ilce": "Merkez", "ev_tipi": "Daire",
        "oda_sayisi": "3+1", "brut_m2": 150, "bina_yasi": 23, "bulundugu_kat": 5,
        "toplam_kat": 5, "asansor": True, "otopark": True, "esyali": False,
        "site_icerisinde": True, "balkon": True, "isitma": "Merkezi", "kira": 35000,
        "kaynak_site": "sahibinden", "ilan_tarihi": "2026-12-09",
    }


def test_aidat_fiyat_sanilmaz(referans):
    # Aidat satırı "1.000" ile biter ama "TL" ile bitmez; kira olarak alınmamalı.
    assert ilan_ayristir(ORNEK, referans)["kira"] == 35000


def test_fiyat_baslik_sonunda_olabilir(referans):
    metin = ORNEK.replace("35.000 TL\n", "MERKEZDE GENİŞ 3+1 DAİRE 43.000 TL \n")
    assert ilan_ayristir(metin, referans)["kira"] == 43000


def test_fiyat_yoksa_anlasilir_hata(referans):
    with pytest.raises(AyristirmaHatasi, match="fiyat"):
        ilan_ayristir(ORNEK.replace("35.000 TL\n", ""), referans)


def test_konum_yoksa_anlasilir_hata(referans):
    with pytest.raises(AyristirmaHatasi, match="konum"):
        ilan_ayristir(ORNEK.replace("Çanakkale / Merkez / Barbaros Mh.\n", ""), referans)


def test_referansta_olmayan_ilce_reddedilir(referans):
    with pytest.raises(AyristirmaHatasi, match="referans"):
        ilan_ayristir(ORNEK.replace("/ Merkez /", "/ Ezine /"), referans)


@pytest.mark.parametrize("deger, beklenen", [
    ("0", 0), ("0 (oturuma hazır)", 0), ("5-10 arası", 7), ("21-25 arası", 23),
    ("31 ve üzeri", 33),
])
def test_bina_yasi(deger, beklenen):
    assert bina_yasi_cevir(deger) == beklenen


@pytest.mark.parametrize("deger, beklenen", [
    ("2+1", "2+1"), ("Stüdyo (1+0)", "1+0"), ("1.5+1", "1+1"), ("2,5+1", "2+1"),
])
def test_oda(deger, beklenen):
    assert oda_cevir(deger) == beklenen


def test_desteklenmeyen_oda_reddedilir():
    with pytest.raises(AyristirmaHatasi):
        oda_cevir("5+1")


@pytest.mark.parametrize("deger, beklenen", [
    ("3", 3), ("Yüksek Giriş", 0), ("Bahçe Katı", 0), ("Kot 1", -1),
    ("Bodrum Kat", -1), ("Çatı Katı", 6),
])
def test_kat(deger, beklenen):
    assert kat_cevir(deger, toplam_kat=6) == beklenen


@pytest.mark.parametrize("deger, beklenen", [
    ("Kombi (Doğalgaz)", "Kombi (Doğalgaz)"), ("Doğalgaz (Kombi)", "Kombi (Doğalgaz)"),
    ("Merkezi (Pay Ölçer)", "Merkezi"), ("Klima", "Klima"), ("Doğalgaz Sobası", "Soba"),
])
def test_isitma(deger, beklenen):
    assert isitma_cevir(deger) == beklenen


def test_birden_fazla_ilan_ve_tekrar(referans):
    metin = ORNEK + "\n---\n" + ORNEK + "\n---\n" + ORNEK.replace("35.000 TL\n", "")
    sonuc = metinleri_ayristir(metin, referans)
    assert len(sonuc.satirlar) == 1
    assert len(sonuc.hatalar) == 2
    assert "zaten var" in sonuc.hatalar[0]
    assert "fiyat" in sonuc.hatalar[1]
