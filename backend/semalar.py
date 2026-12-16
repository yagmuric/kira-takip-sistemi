"""API istek / yanıt şemaları (Pydantic). Geçerli değerler ml.config ile aynıdır."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ml import config

EvTipi = Literal[tuple(config.EV_TIPLERI)]
OdaSayisi = Literal[tuple(config.ODA_SAYILARI)]
Isitma = Literal[tuple(config.ISITMA_TIPLERI)]
UyariKodu = Literal["uygun", "biraz_yuksek", "yuksek"]
Kaynak = Literal["gercek", "sentetik"]


class IlanOzellikleri(BaseModel):
    """Bir evin özellikleri (tahmin için gereken her şey)."""

    model_config = ConfigDict(json_schema_extra={"example": {
        "il": "Çanakkale", "ilce": "Merkez", "ev_tipi": "Daire", "oda_sayisi": "2+1", "brut_m2": 95,
        "bina_yasi": 8, "bulundugu_kat": 2, "toplam_kat": 5, "asansor": True, "otopark": False,
        "esyali": False, "site_icerisinde": False, "balkon": True, "isitma": "Kombi (Doğalgaz)",
    }})

    il: str = Field(min_length=1, max_length=50)
    ilce: str = Field(min_length=1, max_length=50)
    ev_tipi: EvTipi
    oda_sayisi: OdaSayisi
    brut_m2: int = Field(ge=15, le=1000, description="Brüt alan (m²)")
    bina_yasi: int = Field(ge=0, le=150, description="Yıl; 0 = sıfır bina")
    bulundugu_kat: int = Field(ge=-2, le=80, description="-1 = bodrum, 0 = zemin")
    toplam_kat: int = Field(ge=1, le=80)
    asansor: bool
    otopark: bool
    esyali: bool
    site_icerisinde: bool
    balkon: bool
    isitma: Isitma

    @model_validator(mode="after")
    def _kat_tutarli(self):
        if self.bulundugu_kat > self.toplam_kat:
            raise ValueError("bulundugu_kat, toplam_kat'tan büyük olamaz")
        return self


class TahminIstegi(IlanOzellikleri):
    kira: int | None = Field(default=None, ge=500, le=10_000_000,
                             description="İlan fiyatı (TL). Verilirse fiyat uyarısı da hesaplanır.")


class Katki(BaseModel):
    grup: str = Field(description="Özellik grubu, ör. 'Eşya'")
    deger: str = Field(description="İlandaki değeri, ör. 'Eşyalı'")
    yuzde: float = Field(description="Başlangıca göre etkisi (%)")
    tl: int = Field(description="TL karşılığı")


class Aciklama(BaseModel):
    baslangic_etiketi: str
    baslangic_tl: int
    katkilar: list[Katki]


class Uyari(BaseModel):
    kod: UyariKodu
    etiket: str
    fark_yuzde: float = Field(description="(ilan fiyatı − tahmini adil kira) / tahmini adil kira × 100")
    mesaj: str


class Tahmin(BaseModel):
    tahmini_adil_kira: int
    alt_sinir: int
    ust_sinir: int
    hata_payi_yuzde: float = Field(description="Modelin testte ölçülen ortalama yüzde hatası")


class TahminYaniti(Tahmin):
    uyari: Uyari | None
    aciklama: Aciklama


class IlanOzet(IlanOzellikleri):
    ilan_id: int
    kira: int
    kaynak: Kaynak = Field(description="gercek: elle derlenen gerçek ilan; sentetik: model geliştirme için üretilmiş örnek")
    tahmini_adil_kira: int
    uyari: Uyari


class IlanDetay(IlanOzet):
    alt_sinir: int
    ust_sinir: int
    hata_payi_yuzde: float
    aciklama: Aciklama


class IlanListesi(BaseModel):
    toplam: int
    sayfa: int
    sayfa_boyutu: int
    sayfa_sayisi: int
    ilanlar: list[IlanOzet]


class IlceSecenegi(BaseModel):
    ad: str
    ilan_sayisi: int


class Secenekler(BaseModel):
    iller: dict[str, list[IlceSecenegi]]
    ev_tipleri: list[str]
    oda_sayilari: list[str]
    isitma_tipleri: list[str]
    uyari_siniflari: dict[str, str]
    siralamalar: list[str]
    kira_araligi: tuple[int, int]
    m2_araligi: tuple[int, int]
    uyari_esikleri: dict[str, float]
    kaynak_sayilari: dict[str, int]


class Saglik(BaseModel):
    durum: str
    model: str
    ilan_sayisi: int
    hata_payi_yuzde: float
    uyari_dagilimi: dict[str, int]
    kaynak_dagilimi: dict[str, int]
