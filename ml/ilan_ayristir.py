"""İlan sitesinden kopyalanan ilan metinlerini gerçek ilan şablonuna çevirir.

Kullanım:
    1. İlan sayfasını tarayıcıda açın. Fiyatı ve konumu ("Çanakkale / Merkez /
       Barbaros Mh.") içeren üst kısımdan başlayıp "İlan Bilgileri" listesinin
       sonuna kadar seçip kopyalayın.
    2. data/raw/ilan_metinleri.txt dosyasına yapıştırın. İlanların arasına
       tek başına bir satırda --- yazın.
    3. Proje kökünde çalıştırın:
           python -m ml.ilan_ayristir
       Çıktı: data/raw/gercek_ilanlar.csv (her çalıştırmada baştan yazılır).

Metindeki satıcı adı, telefon ve açıklama gibi bilgiler okunmaz ve CSV'ye
yazılmaz. Okunamayan ilanlar nedeniyle birlikte ekrana yazılır ve atlanır.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from ml import config

METIN_DOSYASI = config.VERI_KLASORU / "raw" / "ilan_metinleri.txt"
CIKTI_DOSYASI = config.VERI_KLASORU / "raw" / "gercek_ilanlar.csv"
SUTUNLAR = config.TUM_SUTUNLAR + ["kaynak_site", "ilan_tarihi"]

AYLAR = {
    "ocak": 1, "şubat": 2, "mart": 3, "nisan": 4, "mayıs": 5, "haziran": 6,
    "temmuz": 7, "ağustos": 8, "eylül": 9, "ekim": 10, "kasım": 11, "aralık": 12,
}

# Sitedeki etiket -> metindeki satır başı. Etiket ile değer arasında boşluk
# olmayabilir ("m² (Brüt)150"), bu yüzden yalnızca satır başına bakılır.
ETIKETLER = {
    "ilan_no": "İlan No",
    "ilan_tarihi": "İlan Tarihi",
    "emlak_tipi": "Emlak Tipi",
    "brut_m2": "m² (Brüt)",
    "oda_sayisi": "Oda Sayısı",
    "bina_yasi": "Bina Yaşı",
    "toplam_kat": "Kat Sayısı",
    "bulundugu_kat": "Bulunduğu Kat",
    "isitma": "Isıtma",
    "balkon": "Balkon",
    "asansor": "Asansör",
    "otopark": "Otopark",
    "esyali": "Eşyalı",
    "site_icerisinde": "Site İçerisinde",
}

KAT_SIFIR = {"giriş katı", "yüksek giriş", "bahçe katı", "zemin kat", "villa katı", "müstakil"}
KAT_BODRUM = {"bodrum kat", "bodrum ve zemin", "kot 1", "kot 2", "kot 3", "kot 4"}
KAT_EN_UST = {"çatı katı", "en üst kat"}


class AyristirmaHatasi(ValueError):
    """İlan şablona çevrilemediğinde fırlatılır; mesaj kullanıcıya gösterilir."""


@dataclass
class Sonuc:
    satirlar: list[dict] = field(default_factory=list)
    hatalar: list[str] = field(default_factory=list)


def _kucuk(metin: str) -> str:
    return metin.replace("I", "ı").replace("İ", "i").lower().strip()


def _alanlari_oku(satirlar: list[str]) -> dict[str, str]:
    alanlar: dict[str, str] = {}
    for satir in satirlar:
        for anahtar, etiket in ETIKETLER.items():
            if anahtar not in alanlar and satir.startswith(etiket):
                alanlar[anahtar] = satir[len(etiket):].strip()
    return alanlar


def _tam_sayi(deger: str, ad: str) -> int:
    rakamlar = deger.replace(".", "").strip()
    if not re.fullmatch(r"-?\d+", rakamlar):
        raise AyristirmaHatasi(f"{ad} okunamadı: '{deger}'")
    return int(rakamlar)


def _var_mi(deger: str) -> bool:
    return _kucuk(deger) not in {"yok", "hayır", "hayir", ""}


def fiyat_bul(satirlar: list[str]) -> int:
    """'... 28.000 TL' ile biten ilk satırı aylık kira olarak alır.

    Fiyat ayrı bir satırda ya da ilan başlığının sonunda olabilir. Aidat ve
    depozito satırları ("Aidat (TL)1.000") TL ile bitmediği için karışmaz.
    """
    for satir in satirlar:
        eslesme = re.search(r"(?:^|\s)(\d{1,3}(?:\.\d{3})+|\d+)\s*TL$", satir.strip())
        if eslesme:
            return int(eslesme.group(1).replace(".", ""))
    raise AyristirmaHatasi("fiyat bulunamadı (sayfanın üstündeki '28.000 TL' satırını da kopyalayın)")


def konum_bul(satirlar: list[str], referans: dict) -> tuple[str, str]:
    """'Çanakkale / Merkez / Barbaros Mh.' satırından il ve ilçeyi çıkarır."""
    iller = referans["iller"]
    for satir in satirlar:
        parcalar = [p.strip() for p in satir.split("/")]
        if len(parcalar) >= 2 and parcalar[0] in iller:
            il, ilce = parcalar[0], parcalar[1]
            if ilce not in iller[il]["ilceler"]:
                raise AyristirmaHatasi(f"{il} / {ilce}: bu ilçe referans listede yok, ilan kullanılamaz")
            return il, ilce
    raise AyristirmaHatasi("konum bulunamadı ('Çanakkale / İlçe / Mahalle' satırını da kopyalayın)")


def ev_tipi_cevir(deger: str) -> str:
    d = _kucuk(deger)
    if "rezidans" in d:
        return "Rezidans"
    if "müstakil" in d or "villa" in d:
        return "Müstakil Ev"
    if "daire" in d:
        return "Daire"
    raise AyristirmaHatasi(f"konut tipi desteklenmiyor: '{deger}'")


def oda_cevir(deger: str) -> str:
    # Buçuklu oda ("1.5+1") küçük bir ara oda demek; bir alt sınıfa yuvarlanır.
    eslesme = re.search(r"(\d)(?:[.,]5)?\+(\d)", deger)
    oda = f"{eslesme.group(1)}+{eslesme.group(2)}" if eslesme else ""
    if oda not in config.ODA_SAYILARI:
        raise AyristirmaHatasi(f"oda sayısı desteklenmiyor: '{deger}' (1+0 ile 4+1 arası)")
    return oda


def bina_yasi_cevir(deger: str) -> int:
    d = _kucuk(deger)
    aralik = re.fullmatch(r"(\d+)\s*-\s*(\d+)\s*arası", d)
    if aralik:
        return (int(aralik.group(1)) + int(aralik.group(2))) // 2
    ustu = re.fullmatch(r"(\d+)\s*ve üzeri", d)
    if ustu:
        return int(ustu.group(1)) + 2
    bastaki_sayi = re.match(r"(\d+)\b", d)  # "0 (oturuma hazır)" -> 0
    if bastaki_sayi:
        return int(bastaki_sayi.group(1))
    return _tam_sayi(d, "bina yaşı")


def kat_cevir(deger: str, toplam_kat: int) -> int:
    d = _kucuk(deger)
    if d in KAT_SIFIR:
        return 0
    if d in KAT_BODRUM:
        return -1
    if d in KAT_EN_UST:
        return toplam_kat
    ustu = re.fullmatch(r"(\d+)\s*ve üzeri", d)
    if ustu:
        return int(ustu.group(1))
    return _tam_sayi(d, "bulunduğu kat")


def isitma_cevir(deger: str) -> str:
    d = _kucuk(deger)
    if "merkezi" in d:
        return "Merkezi"
    if "kombi" in d:
        return "Kombi (Doğalgaz)"
    if "klima" in d:
        return "Klima"
    if "soba" in d:
        return "Soba"
    raise AyristirmaHatasi(f"ısıtma tipi desteklenmiyor: '{deger}'")


def tarih_cevir(deger: str) -> str:
    parcalar = _kucuk(deger).split()
    if len(parcalar) == 3 and parcalar[1] in AYLAR:
        return date(int(parcalar[2]), AYLAR[parcalar[1]], int(parcalar[0])).isoformat()
    return date.today().isoformat()


def ilan_ayristir(metin: str, referans: dict, kaynak_site: str = "sahibinden") -> dict:
    """Tek ilanın metnini şablon satırına çevirir."""
    satirlar = [s.strip() for s in metin.splitlines() if s.strip()]
    alanlar = _alanlari_oku(satirlar)
    eksik = [ETIKETLER[a] for a in ("ilan_no", "emlak_tipi", "brut_m2", "oda_sayisi",
                                    "bina_yasi", "toplam_kat", "bulundugu_kat", "isitma")
             if a not in alanlar]
    if eksik:
        raise AyristirmaHatasi("eksik alan: " + ", ".join(eksik))

    il, ilce = konum_bul(satirlar, referans)
    toplam_kat = _tam_sayi(alanlar["toplam_kat"], "kat sayısı")
    return {
        "ilan_id": _tam_sayi(alanlar["ilan_no"], "ilan no"),
        "il": il,
        "ilce": ilce,
        "ev_tipi": ev_tipi_cevir(alanlar["emlak_tipi"]),
        "oda_sayisi": oda_cevir(alanlar["oda_sayisi"]),
        "brut_m2": _tam_sayi(alanlar["brut_m2"], "brüt m²"),
        "bina_yasi": bina_yasi_cevir(alanlar["bina_yasi"]),
        "bulundugu_kat": kat_cevir(alanlar["bulundugu_kat"], toplam_kat),
        "toplam_kat": toplam_kat,
        "asansor": _var_mi(alanlar.get("asansor", "")),
        "otopark": _var_mi(alanlar.get("otopark", "")),
        "esyali": _var_mi(alanlar.get("esyali", "")),
        "site_icerisinde": _var_mi(alanlar.get("site_icerisinde", "")),
        "balkon": _var_mi(alanlar.get("balkon", "")),
        "isitma": isitma_cevir(alanlar["isitma"]),
        "kira": fiyat_bul(satirlar),
        "kaynak_site": kaynak_site,
        "ilan_tarihi": tarih_cevir(alanlar.get("ilan_tarihi", "")),
    }


def metinleri_ayristir(metin: str, referans: dict) -> Sonuc:
    """'---' satırlarıyla ayrılmış ilanları çevirir; aynı ilan numarasını bir kez alır."""
    sonuc = Sonuc()
    gorulen: set[int] = set()
    bloklar = re.split(r"^\s*-{3,}\s*$", metin, flags=re.MULTILINE)
    for sira, blok in enumerate(bloklar, start=1):
        if not blok.strip():
            continue
        try:
            satir = ilan_ayristir(blok, referans)
        except AyristirmaHatasi as hata:
            sonuc.hatalar.append(f"{sira}. ilan: {hata}")
            continue
        if satir["ilan_id"] in gorulen:
            sonuc.hatalar.append(f"{sira}. ilan: {satir['ilan_id']} numaralı ilan zaten var, atlandı")
            continue
        gorulen.add(satir["ilan_id"])
        sonuc.satirlar.append(satir)
    return sonuc


def main() -> int:
    if not METIN_DOSYASI.exists():
        METIN_DOSYASI.write_text("", encoding="utf-8")
        print(f"{METIN_DOSYASI} oluşturuldu. İlan metinlerini buraya yapıştırıp tekrar çalıştırın.")
        return 1
    referans = json.loads(config.REFERANS_DOSYASI.read_text(encoding="utf-8"))
    sonuc = metinleri_ayristir(METIN_DOSYASI.read_text(encoding="utf-8"), referans)

    with CIKTI_DOSYASI.open("w", encoding="utf-8-sig", newline="") as dosya:
        yazici = csv.DictWriter(dosya, fieldnames=SUTUNLAR)
        yazici.writeheader()
        yazici.writerows(sonuc.satirlar)

    print(f"{len(sonuc.satirlar)} ilan yazıldı -> {CIKTI_DOSYASI}")
    for hata in sonuc.hatalar:
        print("  atlandı:", hata)
    return 0


if __name__ == "__main__":
    sys.exit(main())
