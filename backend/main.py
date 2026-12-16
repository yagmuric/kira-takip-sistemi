"""Kira Takip Sistemi API.

Çalıştırma:
    uvicorn backend.main:app --reload
Etkileşimli dokümantasyon: http://127.0.0.1:8000/docs
"""
import math
import sqlite3
from contextlib import asynccontextmanager
from typing import Annotated

import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware

from backend import semalar as s
from backend import veritabani as vt
from backend.ayarlar import Ayarlar
from backend.servis import TahminServisi
from ml import config
from ml.aciklama import Aciklama as AciklamaSonucu
from ml.uyari import SINIF_ADLARI, SINIF_KODLARI, fiyat_farki_yuzde, uyari_mesaji, uyari_sinifi


_TR_ALFABE = "abcçdefgğhıijklmnoöprsştuüvyz"


def tr_sirala(metin: str) -> list[int]:
    """Türk alfabesine göre sıralama anahtarı (Ç, Ğ, İ, Ö, Ş, Ü doğru yerde)."""
    kucuk = metin.replace("I", "ı").replace("İ", "i").lower()
    return [_TR_ALFABE.index(c) if c in _TR_ALFABE else 100 + ord(c) for c in kucuk]


def _yuvarla(tl: float, adim: int = 10) -> int:
    return int(round(tl / adim) * adim)


def _uyari(sinif: int, fark: float) -> s.Uyari:
    return s.Uyari(kod=SINIF_KODLARI[sinif], etiket=SINIF_ADLARI[sinif], fark_yuzde=round(float(fark), 1),
                   mesaj=uyari_mesaji(sinif, float(fark)))


def _aciklama(a: AciklamaSonucu) -> s.Aciklama:
    return s.Aciklama(
        baslangic_etiketi=a.baz_etiketi, baslangic_tl=int(round(a.baz_tl)),
        katkilar=[s.Katki(grup=k.grup, deger=k.deger, yuzde=round(k.yuzde, 1), tl=int(round(k.tl))) for k in a.katkilar],
    )


def _satir_ozellikleri(satir: sqlite3.Row) -> dict:
    d = dict(satir)
    for b in vt.BOOL_SUTUNLAR:
        d[b] = bool(d[b])
    return d


def _ilan_ozet(satir: sqlite3.Row) -> s.IlanOzet:
    d = _satir_ozellikleri(satir)
    return s.IlanOzet(**{k: d[k] for k in config.TUM_SUTUNLAR},
                      kaynak=d["kaynak"], tahmini_adil_kira=_yuvarla(d["tahmini_adil_kira"]),
                      uyari=_uyari(d["uyari"], d["fark_yuzde"]))


def uygulama_olustur(ayarlar: Ayarlar | None = None) -> FastAPI:
    ayarlar = ayarlar or Ayarlar()

    @asynccontextmanager
    async def yasam_dongusu(app: FastAPI):
        arka_plan = pd.read_csv(ayarlar.kaynak_veri, encoding="utf-8-sig")[config.TUM_SUTUNLAR]
        servis = TahminServisi(ayarlar.model, ayarlar.model_bilgi, arka_plan)
        baglanti = vt.baglan(ayarlar.veritabani)
        app.state.servis, app.state.baglanti = servis, baglanti
        app.state.veritabani_islemi = vt.hazirla(baglanti, ayarlar.kaynak_veri, servis, ayarlar.gercek_veri)
        yield
        baglanti.close()

    app = FastAPI(
        title="Kira Takip Sistemi API",
        description="Kiralık ilanlar için adil kira tahmini, fiyat uyarısı (🟢/🟡/🔴) ve 'Neden bu fiyat?' açıklaması.",
        version="0.1.0",
        lifespan=yasam_dongusu,
    )
    app.add_middleware(CORSMiddleware, allow_origins=ayarlar.izinli_kokenler,
                       allow_methods=["GET", "POST"], allow_headers=["*"])

    def servis_al(request: Request) -> TahminServisi:
        return request.app.state.servis

    def baglanti_al(request: Request) -> sqlite3.Connection:
        return request.app.state.baglanti

    Servis = Annotated[TahminServisi, Depends(servis_al)]
    Baglanti = Annotated[sqlite3.Connection, Depends(baglanti_al)]

    @app.get("/", include_in_schema=False)
    def kok():
        return {"ad": "Kira Takip Sistemi API", "dokumantasyon": "/docs"}

    @app.get("/saglik", response_model=s.Saglik, summary="Sistem durumu")
    def saglik(servis: Servis, baglanti: Baglanti):
        ozet = vt.ozet_bilgiler(baglanti)
        return s.Saglik(
            durum="hazir", model=servis.model_adi, ilan_sayisi=ozet["satir"]["n"],
            hata_payi_yuzde=round(servis.hata_payi_yuzde, 2),
            uyari_dagilimi={SINIF_KODLARI[k]: v for k, v in sorted(ozet["uyari_sayilari"].items())},
            kaynak_dagilimi=ozet["kaynak_sayilari"],
        )

    @app.get("/secenekler", response_model=s.Secenekler, summary="Filtre ekranı için seçenekler")
    def secenekler(servis: Servis, baglanti: Baglanti):
        ozet = vt.ozet_bilgiler(baglanti)
        iller = {
            il: [s.IlceSecenegi(ad=ilce, ilan_sayisi=ozet["ilce_sayilari"].get((il, ilce), 0))
                 for ilce in sorted(d["ilceler"], key=tr_sirala)]
            for il, d in servis.referans["iller"].items()
        }
        r = ozet["satir"]
        return s.Secenekler(
            iller=iller, ev_tipleri=config.EV_TIPLERI, oda_sayilari=config.ODA_SAYILARI,
            isitma_tipleri=config.ISITMA_TIPLERI, uyari_siniflari=dict(zip(SINIF_KODLARI, SINIF_ADLARI)),
            siralamalar=list(vt.SIRALAMALAR), kira_araligi=(r["min_kira"], r["max_kira"]),
            m2_araligi=(r["min_m2"], r["max_m2"]),
            uyari_esikleri={"sari": config.UYARI_ESIGI_SARI, "kirmizi": config.UYARI_ESIGI_KIRMIZI},
            kaynak_sayilari={k: ozet["kaynak_sayilari"].get(k, 0) for k in vt.KAYNAKLAR},
        )

    @app.get("/ilanlar", response_model=s.IlanListesi, summary="İlanları filtrele ve listele")
    def ilanlar(
        baglanti: Baglanti,
        il: str | None = None,
        ilce: Annotated[list[str] | None, Query()] = None,
        ev_tipi: Annotated[list[s.EvTipi] | None, Query()] = None,
        oda_sayisi: Annotated[list[s.OdaSayisi] | None, Query()] = None,
        isitma: Annotated[list[s.Isitma] | None, Query()] = None,
        uyari: Annotated[list[s.UyariKodu] | None, Query(description="uygun / biraz_yuksek / yuksek")] = None,
        kaynak: Annotated[list[s.Kaynak] | None, Query(description="gercek / sentetik")] = None,
        min_kira: Annotated[int | None, Query(ge=0)] = None,
        max_kira: Annotated[int | None, Query(ge=0)] = None,
        min_m2: Annotated[int | None, Query(ge=0)] = None,
        max_m2: Annotated[int | None, Query(ge=0)] = None,
        max_bina_yasi: Annotated[int | None, Query(ge=0)] = None,
        asansor: bool | None = None,
        otopark: bool | None = None,
        esyali: bool | None = None,
        site_icerisinde: bool | None = None,
        balkon: bool | None = None,
        siralama: Annotated[str, Query(description=", ".join(vt.SIRALAMALAR))] = "varsayilan",
        sayfa: Annotated[int, Query(ge=1)] = 1,
        sayfa_boyutu: Annotated[int, Query(ge=1, le=100)] = 20,
    ):
        if siralama not in vt.SIRALAMALAR:
            raise HTTPException(422, f"Geçersiz sıralama. Seçenekler: {', '.join(vt.SIRALAMALAR)}")
        f = vt.IlanFiltresi(
            il=il, ilce=ilce or [], ev_tipi=ev_tipi or [], oda_sayisi=oda_sayisi or [], isitma=isitma or [],
            uyari=[SINIF_KODLARI.index(u) for u in (uyari or [])], kaynak=kaynak or [],
            min_kira=min_kira, max_kira=max_kira, min_m2=min_m2, max_m2=max_m2, max_bina_yasi=max_bina_yasi,
            asansor=asansor, otopark=otopark, esyali=esyali, site_icerisinde=site_icerisinde, balkon=balkon,
            siralama=siralama, sayfa=sayfa, sayfa_boyutu=sayfa_boyutu,
        )
        toplam, satirlar = vt.ilanlari_getir(baglanti, f)
        return s.IlanListesi(toplam=toplam, sayfa=sayfa, sayfa_boyutu=sayfa_boyutu,
                             sayfa_sayisi=max(1, math.ceil(toplam / sayfa_boyutu)),
                             ilanlar=[_ilan_ozet(r) for r in satirlar])

    @app.get("/ilanlar/{ilan_id}", response_model=s.IlanDetay, summary="İlan detayı ve 'Neden bu fiyat?'")
    def ilan_detay(ilan_id: int, servis: Servis, baglanti: Baglanti):
        satir = vt.ilan_getir(baglanti, ilan_id)
        if satir is None:
            raise HTTPException(404, "İlan bulunamadı")
        ozet = _ilan_ozet(satir)
        tahmin = float(satir["tahmini_adil_kira"])
        alt, ust = servis.aralik(tahmin)
        aciklama = servis.acikla(pd.DataFrame([_satir_ozellikleri(satir)]))
        return s.IlanDetay(**ozet.model_dump(), alt_sinir=_yuvarla(alt), ust_sinir=_yuvarla(ust),
                           hata_payi_yuzde=round(servis.hata_payi_yuzde, 1), aciklama=_aciklama(aciklama))

    @app.post("/tahmin", response_model=s.TahminYaniti, summary="Herhangi bir ev için adil kira tahmini")
    def tahmin(istek: s.TahminIstegi, servis: Servis):
        if not servis.ilce_gecerli_mi(istek.il, istek.ilce):
            raise HTTPException(422, f"Desteklenmeyen il/ilçe: {istek.ilce}, {istek.il}. "
                                     "Geçerli değerler için /secenekler uç noktasına bakın.")
        ilan = pd.DataFrame([istek.model_dump(exclude={"kira"})])
        tahmin_tl = float(servis.tahmin_et(ilan)[0])
        alt, ust = servis.aralik(tahmin_tl)
        uyari = None
        if istek.kira is not None:
            uyari = _uyari(int(uyari_sinifi(istek.kira, tahmin_tl)), float(fiyat_farki_yuzde(istek.kira, tahmin_tl)))
        return s.TahminYaniti(tahmini_adil_kira=_yuvarla(tahmin_tl), alt_sinir=_yuvarla(alt), ust_sinir=_yuvarla(ust),
                              hata_payi_yuzde=round(servis.hata_payi_yuzde, 1), uyari=uyari,
                              aciklama=_aciklama(servis.acikla(ilan)))

    return app


app = uygulama_olustur()
