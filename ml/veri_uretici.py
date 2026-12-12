"""Gerçek verilerle ayarlanmış sentetik kiralık ilan üretici.

Mantık
------
1. Her ilçenin ortalama m² kirası (Emlakjet, Kasım 2026) referans alınır.
2. Evin özelliklerine göre bu değer artırılır / azaltılır
   (yeni bina, asansör, eşyalı, site içi vb.).
3. Modelin göremeyeceği etkenler (manzara, tadilat, ev sahibinin tutumu...)
   için küçük bir rastgele "gizli kalite" gürültüsü eklenir -> `adil_kira`.
4. İlanların çoğu adil kiraya yakın fiyatlanır; bir kısmı ise bilerek
   %15–45 fazla fiyatlanır -> `kira` (ilan fiyatı).
   Böylece uyarı sisteminin fazla fiyatlı ilanları ne kadar yakaladığı ölçülebilir.

Kullanım:
    python -m ml.veri_uretici                 # varsayılan: 4000 ilan
    python -m ml.veri_uretici --adet 10000 --tohum 7
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from ml import config

# --- Fiyatı etkileyen çarpanlar (ayarlanabilir varsayımlar) ----------------
EV_TIPI_CARPANI = {"Daire": 1.00, "Müstakil Ev": 0.95, "Rezidans": 1.25}
ISITMA_CARPANI = {"Kombi (Doğalgaz)": 1.00, "Merkezi": 1.02, "Klima": 0.93, "Soba": 0.85}
ASANSOR_CARPANI = 1.05
OTOPARK_CARPANI = 1.04
ESYALI_CARPANI = 1.15
SITE_CARPANI = 1.08
BALKON_CARPANI = 1.02

# Oda sayısına göre brüt m² aralığı
ODA_M2_ARALIGI = {
    "1+0": (25, 45),
    "1+1": (45, 70),
    "2+1": (75, 110),
    "3+1": (110, 150),
    "4+1": (150, 220),
}

# İl bazında oda sayısı dağılımı (Çanakkale'de öğrenci etkisiyle küçük evler fazla)
ODA_OLASILIKLARI = {
    "Çanakkale": [0.15, 0.30, 0.30, 0.20, 0.05],
    "İstanbul": [0.07, 0.25, 0.38, 0.24, 0.06],
}

# Çanakkale'de ilanların çoğu Merkez'de (üniversite); diğer ilçeler eşit paylaşır
CANAKKALE_MERKEZ_PAYI = 0.45

IL_PAYLARI = {"Çanakkale": 0.40, "İstanbul": 0.60}

FAZLA_FIYATLI_ORANI = 0.20           # ilanların ~%20'si bilerek pahalı
FAZLA_FIYAT_ARALIGI = (0.15, 0.45)   # %15–45 fazla
NORMAL_PAZARLIK_SAPMASI = 0.04       # normal ilanlarda ±%4 civarı sapma
GIZLI_KALITE_SAPMASI = 0.07          # modelin göremeyeceği etkenler


def referans_yukle(yol: Path = config.REFERANS_DOSYASI) -> dict:
    """İlçe bazındaki m² kira referans dosyasını okur."""
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


def bina_yasi_carpani(yas: int) -> float:
    if yas <= 5:
        return 1.10
    if yas <= 10:
        return 1.04
    if yas <= 20:
        return 1.00
    if yas <= 30:
        return 0.92
    return 0.85


def kat_carpani(kat: int, toplam_kat: int, ev_tipi: str) -> float:
    if ev_tipi == "Müstakil Ev":
        return 1.00
    if kat < 0:            # bodrum
        return 0.85
    if kat == 0:           # zemin / giriş
        return 0.94
    if kat == toplam_kat and toplam_kat >= 3:  # en üst kat (çatı)
        return 0.97
    return 1.00


def buyukluk_carpani(m2: float) -> float:
    """Küçük evlerin m² fiyatı daha yüksektir (90 m² = 1.0)."""
    return (m2 / 90) ** -0.10


def adil_kira_hesapla(ilan: dict, ilce_m2: float) -> float:
    """Gürültüsüz, sadece özelliklere bağlı adil kira (TL)."""
    carpan = (
        EV_TIPI_CARPANI[ilan["ev_tipi"]]
        * bina_yasi_carpani(ilan["bina_yasi"])
        * kat_carpani(ilan["bulundugu_kat"], ilan["toplam_kat"], ilan["ev_tipi"])
        * ISITMA_CARPANI[ilan["isitma"]]
        * buyukluk_carpani(ilan["brut_m2"])
        * (ASANSOR_CARPANI if ilan["asansor"] else 1.0)
        * (OTOPARK_CARPANI if ilan["otopark"] else 1.0)
        * (ESYALI_CARPANI if ilan["esyali"] else 1.0)
        * (SITE_CARPANI if ilan["site_icerisinde"] else 1.0)
        * (BALKON_CARPANI if ilan["balkon"] else 1.0)
    )
    return ilce_m2 * ilan["brut_m2"] * carpan


def _ilce_sec(rng: np.random.Generator, il: str, ilceler: list[str]) -> str:
    if il == "Çanakkale" and "Merkez" in ilceler:
        digerleri = [i for i in ilceler if i != "Merkez"]
        agirliklar = [CANAKKALE_MERKEZ_PAYI] + [
            (1 - CANAKKALE_MERKEZ_PAYI) / len(digerleri)
        ] * len(digerleri)
        return str(rng.choice(["Merkez"] + digerleri, p=agirliklar))
    return str(rng.choice(ilceler))


def _tek_ilan_uret(rng: np.random.Generator, il: str, ilce: str) -> dict:
    """Bir ilanın özelliklerini birbiriyle tutarlı şekilde üretir."""
    # Ev tipi
    rezidans_olasiligi = 0.10 if il == "İstanbul" else 0.03
    ev_tipi = str(rng.choice(
        config.EV_TIPLERI, p=[0.87 - rezidans_olasiligi, 0.13, rezidans_olasiligi]
    ))

    # Oda ve m²
    oda = str(rng.choice(config.ODA_SAYILARI, p=ODA_OLASILIKLARI.get(il, ODA_OLASILIKLARI["İstanbul"])))
    m2_min, m2_max = ODA_M2_ARALIGI[oda]
    m2 = rng.uniform(m2_min, m2_max)
    if ev_tipi == "Müstakil Ev":
        m2 *= 1.15
    brut_m2 = int(round(m2))

    # Bina yaşı
    if ev_tipi == "Rezidans":
        bina_yasi = int(rng.integers(0, 11))
    else:
        bina_yasi = int(min(rng.gamma(2.0, 7.0), 60))

    # Kat bilgisi (0 = zemin, -1 = bodrum)
    if ev_tipi == "Müstakil Ev":
        toplam_kat = int(rng.integers(1, 4))
        bulundugu_kat = 0
    elif ev_tipi == "Rezidans":
        toplam_kat = int(rng.integers(10, 31))
        bulundugu_kat = int(rng.integers(1, toplam_kat + 1))
    else:
        ust_sinir = 15 if il == "İstanbul" else 8
        toplam_kat = int(rng.integers(2, ust_sinir + 1))
        if rng.random() < 0.04:
            bulundugu_kat = -1
        else:
            bulundugu_kat = int(rng.integers(0, toplam_kat + 1))

    # Asansör: kat sayısı ve bina yaşıyla ilişkili
    if ev_tipi == "Rezidans":
        asansor = True
    elif ev_tipi == "Müstakil Ev":
        asansor = False
    else:
        if toplam_kat >= 5:
            p = 0.92
        elif toplam_kat == 4:
            p = 0.45
        else:
            p = 0.05
        if bina_yasi > 30:
            p *= 0.5
        asansor = bool(rng.random() < p)

    # Site içi, otopark
    site_icerisinde = bool(
        ev_tipi == "Rezidans"
        or rng.random() < (0.10 if ev_tipi == "Müstakil Ev" else 0.25)
    )
    otopark_p = 0.95 if ev_tipi == "Rezidans" else (0.80 if site_icerisinde else 0.30)
    if ev_tipi == "Müstakil Ev":
        otopark_p = 0.70
    otopark = bool(rng.random() < otopark_p)

    # Eşyalı: küçük evlerde (öğrenci) daha yaygın
    esyali_p = 0.45 if oda in ("1+0", "1+1") else 0.15
    if il == "Çanakkale" and oda in ("1+0", "1+1"):
        esyali_p = 0.60
    esyali = bool(rng.random() < esyali_p)

    balkon = bool(rng.random() < (0.60 if oda == "1+0" else 0.85))

    # Isıtma
    if ev_tipi == "Rezidans":
        isitma = str(rng.choice(["Kombi (Doğalgaz)", "Merkezi"], p=[0.5, 0.5]))
    elif ev_tipi == "Müstakil Ev":
        isitma = str(rng.choice(["Kombi (Doğalgaz)", "Soba", "Klima"], p=[0.55, 0.35, 0.10]))
    else:
        isitma = str(rng.choice(config.ISITMA_TIPLERI, p=[0.72, 0.14, 0.08, 0.06]))

    return {
        "il": il,
        "ilce": ilce,
        "ev_tipi": ev_tipi,
        "oda_sayisi": oda,
        "brut_m2": brut_m2,
        "bina_yasi": bina_yasi,
        "bulundugu_kat": bulundugu_kat,
        "toplam_kat": toplam_kat,
        "asansor": asansor,
        "otopark": otopark,
        "esyali": esyali,
        "site_icerisinde": site_icerisinde,
        "balkon": balkon,
        "isitma": isitma,
    }


def veri_uret(adet: int = 4000, tohum: int = 42, referans: dict | None = None) -> pd.DataFrame:
    """`adet` kadar sentetik ilan üretir. Aynı tohum her zaman aynı veriyi verir."""
    if adet <= 0:
        raise ValueError("adet pozitif olmalı")
    referans = referans or referans_yukle()
    rng = np.random.default_rng(tohum)

    iller = list(IL_PAYLARI)
    il_paylari = np.array([IL_PAYLARI[i] for i in iller])

    kayitlar, ham_adil, oranlar = [], [], []
    for i in range(adet):
        il = str(rng.choice(iller, p=il_paylari / il_paylari.sum()))
        ilce_tablosu = referans["iller"][il]["ilceler"]
        ilce = _ilce_sec(rng, il, list(ilce_tablosu))
        ilan = _tek_ilan_uret(rng, il, ilce)
        ilce_m2 = ilce_tablosu[ilce]

        # Adil kira = özelliklerden hesaplanan değer × gizli kalite gürültüsü
        adil = adil_kira_hesapla(ilan, ilce_m2) * rng.lognormal(0.0, GIZLI_KALITE_SAPMASI)

        # İlan fiyatının adil kiradan sapması
        if rng.random() < FAZLA_FIYATLI_ORANI:
            sapma = rng.uniform(*FAZLA_FIYAT_ARALIGI)
        else:
            sapma = rng.normal(0.0, NORMAL_PAZARLIK_SAPMASI)

        ilan["ilan_id"] = i + 1
        ilan["_sapma"] = sapma
        kayitlar.append(ilan)
        ham_adil.append(adil)
        oranlar.append(adil / (ilce_m2 * ilan["brut_m2"]))

    # Normalizasyon: çarpanların ortalaması 1'den büyük olduğu için ham değerler
    # referansın üzerinde kalır. Medyan m² kirasını referansa eşitliyoruz.
    duzeltme = 1.0 / float(np.median(oranlar))

    for ilan, adil in zip(kayitlar, ham_adil):
        adil *= duzeltme
        kira = adil * (1 + ilan.pop("_sapma"))
        ilan["kira"] = int(round(kira / 250) * 250)       # ilanlar genelde yuvarlak olur
        ilan["adil_kira"] = int(round(adil / 10) * 10)
        ilan["fazla_fiyatli"] = bool(ilan["kira"] > ilan["adil_kira"] * 1.10)

    df = pd.DataFrame(kayitlar)
    return df[config.TUM_SUTUNLAR + config.SENTETIK_EK_SUTUNLAR]


def main() -> None:
    parser = argparse.ArgumentParser(description="Sentetik kiralık ilan verisi üretir.")
    parser.add_argument("--adet", type=int, default=4000, help="Üretilecek ilan sayısı")
    parser.add_argument("--tohum", type=int, default=42, help="Tekrarlanabilirlik için rastgelelik tohumu")
    parser.add_argument("--cikti", type=Path, default=config.SENTETIK_VERI_DOSYASI, help="CSV çıktı yolu")
    args = parser.parse_args()

    df = veri_uret(args.adet, args.tohum)
    args.cikti.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.cikti, index=False, encoding="utf-8-sig")  # utf-8-sig: Excel Türkçe karakterleri doğru açar

    print(f"{len(df)} ilan üretildi -> {args.cikti}")
    print(f"Fazla fiyatlı ilan oranı: %{df['fazla_fiyatli'].mean() * 100:.1f}")
    ozet = df.groupby("il")["kira"].agg(["count", "median", "mean"]).round(0)
    print("\nİl bazında kira özeti (TL):")
    print(ozet.to_string())


if __name__ == "__main__":
    main()
