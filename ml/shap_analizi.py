"""Açıklanabilirlik analizi: SHAP önem sıralaması, öğrenilen etkiler ve örnek açıklamalar.

1. Global önem   : Hangi özellik grubu tahmini ortalama ne kadar etkiliyor? (ortalama |SHAP|)
2. Etki doğrulama: Modelin öğrendiği etkiler, veri üreticideki BİLİNEN çarpanlarla ne kadar örtüşüyor?
                   EDA'daki tek değişkenli (naif) karşılaştırmayla yan yana konur.
                   Etki = karşı-olgusal oran: her ilanda yalnızca o özellik değiştirilip
                   tahmin oranının medyanı alınır (ör. tüm ilanlar asansörlü / asansörsüz).
3. Örnek açıklama: "Neden bu fiyat?" ekranının taslağı (şelale grafiği).

Kullanım:
    python -m ml.shap_analizi
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from sklearn.base import clone

from ml import config
from ml import kesifsel_analiz as gorsel
from ml import model_karsilastirma as mk
from ml import ozellikler as oz
from ml import veri_uretici as vu
from ml.aciklama import GRUPLAR, Aciklayici
from ml.uyari import SINIF_ADLARI, fiyat_farki_yuzde, uyari_sinifi

SECILEN = "Doğrusal regresyon (log, Huber)"
YEDEK = "LightGBM (medyan kaybı)"
ETKI_DOSYASI = config.PROJE_KOKU / "docs" / "shap_etkiler.csv"
KAYNAK = "Kaynak: sentetik veri, n = 4.000 ilan; model tüm veriyle eğitildi"
GERCEK_RENK = "#4d4d4d"
ARTI, EKSI = "#257de0", "#dc3c3d"

# LightGBM'in dönüştürülmüş sütunlarını aynı kullanıcı gruplarına eşle
AGAC_GRUPLARI = {
    "kat__il": "Konum", "kat__ilce": "Konum", "say__ilce_ref_m2": "Konum",
    "kat__ev_tipi": "Ev tipi", "kat__isitma": "Isıtma",
    "say__brut_m2": "Büyüklük", "say__oda_no": "Oda sayısı", "say__bina_yasi": "Bina yaşı",
    "say__bulundugu_kat": "Kat", "say__toplam_kat": "Kat", "say__kat_bodrum": "Kat",
    "say__kat_zemin": "Kat", "say__kat_en_ust": "Kat",
    "say__asansor": "Asansör", "say__otopark": "Otopark", "say__esyali": "Eşya",
    "say__site_icerisinde": "Site", "say__balkon": "Balkon",
}


# --- 1. Global önem -----------------------------------------------------------
def global_onem(aciklayici: Aciklayici, lgbm, df: pd.DataFrame) -> pd.DataFrame:
    huber = aciklayici.shap_degerleri(df).abs().mean()
    on, agac = lgbm.regressor_.named_steps["on"], lgbm.regressor_.named_steps["model"]
    X = on.transform(df)
    sv = shap.TreeExplainer(agac).shap_values(X)
    lgbm_df = pd.DataFrame(np.abs(sv), columns=on.get_feature_names_out())
    lgbm_onem = lgbm_df.T.groupby(lgbm_df.columns.map(AGAC_GRUPLARI)).sum().T.mean()
    tablo = pd.DataFrame({SECILEN: huber, YEDEK: lgbm_onem}).loc[GRUPLAR]
    # log uzayındaki ortalama |SHAP| -> "tahmini ortalama yüzde kaç oynatıyor"
    return (np.exp(tablo) - 1) * 100


# --- 2. Etki doğrulama ----------------------------------------------------------
def _yeniden(df_ham: pd.DataFrame, referans: dict) -> pd.DataFrame:
    return oz.ozellik_hazirla(df_ham, referans)


def karsi_olgusal(model, ham: pd.DataFrame, referans: dict, degistir_a, degistir_b,
                  maske: np.ndarray | None = None) -> float:
    """medyan( tahmin(A) / tahmin(B) ) − 1, yüzde olarak."""
    alt = ham[maske] if maske is not None else ham
    a = model.predict(_yeniden(degistir_a(alt.copy()), referans))
    b = model.predict(_yeniden(degistir_b(alt.copy()), referans))
    return float(np.median(a / b) - 1) * 100


def _ata(**degerler):
    def f(d: pd.DataFrame) -> pd.DataFrame:
        for k, v in degerler.items():
            d[k] = v(d) if callable(v) else v
        return d
    return f


def etki_tanimlari(ham: pd.DataFrame) -> list[dict]:
    """(özellik, karşılaştırma, gerçek çarpan, A, B, maske, naif-EDA tanımı)."""
    apartman = (ham["ev_tipi"] != "Müstakil Ev") & (ham["toplam_kat"] >= 3)
    t = []
    for s, ad in [("asansor", "Asansör"), ("otopark", "Otopark"), ("esyali", "Eşyalı"),
                  ("site_icerisinde", "Site içi"), ("balkon", "Balkon")]:
        carpan = {"asansor": vu.ASANSOR_CARPANI, "otopark": vu.OTOPARK_CARPANI, "esyali": vu.ESYALI_CARPANI,
                  "site_icerisinde": vu.SITE_CARPANI, "balkon": vu.BALKON_CARPANI}[s]
        t.append(dict(ozellik=ad, karsilastirma="var / yok", gercek=carpan,
                      a=_ata(**{s: True}), b=_ata(**{s: False}), maske=None,
                      naif=(lambda d, s=s: d[s].astype(bool), lambda d, s=s: ~d[s].astype(bool))))
    t.append(dict(ozellik="Ev tipi: Rezidans", karsilastirma="/ Daire", gercek=vu.EV_TIPI_CARPANI["Rezidans"],
                  a=_ata(ev_tipi="Rezidans"), b=_ata(ev_tipi="Daire"), maske=None,
                  naif=(lambda d: d["ev_tipi"] == "Rezidans", lambda d: d["ev_tipi"] == "Daire")))
    # Müstakil evler her zaman zemin kattadır ve veri üretici onlara zemin kat indirimi uygulamaz.
    # Gerçekçi karşılaştırma: müstakil ev / zemin kattaki daire -> 0.95 / 0.94
    t.append(dict(ozellik="Ev tipi: Müstakil Ev", karsilastirma="/ zemin kat daire",
                  gercek=vu.EV_TIPI_CARPANI["Müstakil Ev"] / vu.kat_carpani(0, 5, "Daire"),
                  a=_ata(ev_tipi="Müstakil Ev", bulundugu_kat=0), b=_ata(ev_tipi="Daire", bulundugu_kat=0), maske=None,
                  naif=(lambda d: d["ev_tipi"] == "Müstakil Ev",
                        lambda d: (d["ev_tipi"] == "Daire") & (d["bulundugu_kat"] == 0))))
    for isi in ["Merkezi", "Klima", "Soba"]:
        t.append(dict(ozellik=f"Isıtma: {isi}", karsilastirma="/ Kombi", gercek=vu.ISITMA_CARPANI[isi],
                      a=_ata(isitma=isi), b=_ata(isitma="Kombi (Doğalgaz)"), maske=None,
                      naif=(lambda d, isi=isi: d["isitma"] == isi, lambda d: d["isitma"] == "Kombi (Doğalgaz)")))
    for etiket, yas, (alt, ust) in [("0–5", 3, (0, 5)), ("6–10", 8, (6, 10)), ("21–30", 25, (21, 30)), ("30+", 40, (31, 200))]:
        t.append(dict(ozellik=f"Bina yaşı {etiket}", karsilastirma="/ 11–20", gercek=vu.bina_yasi_carpani(yas),
                      a=_ata(bina_yasi=yas), b=_ata(bina_yasi=15), maske=None,
                      naif=(lambda d, alt=alt, ust=ust: d["bina_yasi"].between(alt, ust),
                            lambda d: d["bina_yasi"].between(11, 20))))
    ara_kat = lambda d: 1  # noqa: E731
    for etiket, kat, gercek in [("Bodrum kat", -1, 0.85), ("Zemin kat", 0, 0.94), ("En üst kat", "ust", 0.97)]:
        a = _ata(bulundugu_kat=(lambda d: d["toplam_kat"]) if kat == "ust" else kat)
        naif_a = ((lambda d: (d["bulundugu_kat"] == d["toplam_kat"]) & (d["toplam_kat"] >= 3)) if kat == "ust"
                  else (lambda d, kat=kat: d["bulundugu_kat"] == kat))
        t.append(dict(ozellik=etiket, karsilastirma="/ 1. kat (apartman)", gercek=gercek,
                      a=a, b=_ata(bulundugu_kat=ara_kat), maske=apartman.to_numpy(),
                      naif=(naif_a, lambda d: (d["bulundugu_kat"] >= 1) & (d["bulundugu_kat"] < d["toplam_kat"]))))
    t.append(dict(ozellik="Brüt m² +%10", karsilastirma="oda sayısı sabit", gercek=1.1 ** 0.9,
                  a=_ata(brut_m2=lambda d: d["brut_m2"] * 1.1), b=_ata(), maske=None, naif=None))
    return t


def etki_tablosu(modeller: dict, ham: pd.DataFrame, referans: dict) -> pd.DataFrame:
    hazir = oz.ozellik_hazirla(ham, referans)
    goreli = (hazir["kira"] / hazir["brut_m2"]) / hazir["ilce_ref_m2"]
    satirlar = []
    for t in etki_tanimlari(ham):
        satir = {"ozellik": t["ozellik"], "karsilastirma": t["karsilastirma"],
                 "gercek_yuzde": (t["gercek"] - 1) * 100}
        if t["naif"] is not None:
            a_m, b_m = t["naif"][0](ham).to_numpy(), t["naif"][1](ham).to_numpy()
            satir["eda_naif_yuzde"] = (goreli[a_m].median() / goreli[b_m].median() - 1) * 100
        else:
            satir["eda_naif_yuzde"] = np.nan
        for ad, model in modeller.items():
            satir[ad] = karsi_olgusal(model, ham, referans, t["a"], t["b"], t["maske"])
        satirlar.append(satir)
    tablo = pd.DataFrame(satirlar)
    for ad in modeller:
        tablo[f"{ad} hata (puan)"] = tablo[ad] - tablo["gercek_yuzde"]
    return tablo


# --- Grafikler ---------------------------------------------------------------------
def g13_global_onem(onem: pd.DataFrame) -> Path:
    sira = onem[SECILEN].sort_values().index
    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    y = np.arange(len(sira))
    h = 0.38
    for k, (ad, renk) in enumerate([(SECILEN, gorsel.IL_RENKLERI["Çanakkale"]), (YEDEK, gorsel.IL_RENKLERI["İstanbul"])]):
        yk = y + (0.5 - k) * (h + 0.03)
        ax.barh(yk, onem.loc[sira, ad], height=h, color=renk, label=ad)
        for yi, v in zip(yk, onem.loc[sira, ad]):
            ax.text(v + 0.4, yi, f"%{v:.1f}", va="center", fontsize=8, color=gorsel.METIN_IKINCIL)
    ax.set_yticks(y, sira)
    ax.set_xlabel("Tahmini ortalama ne kadar değiştiriyor? (ortalama |SHAP|, %)")
    ax.set_title("Özelliklerin önemi (SHAP)")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right")
    return gorsel.kaydet(fig, "13_shap_ozellik_onemi", KAYNAK)


def g14_etki_karsilastirma(tablo: pd.DataFrame) -> Path:
    t = tablo.dropna(subset=["eda_naif_yuzde"]).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 8.5))
    y = np.arange(len(t))
    h = 0.26
    seriler = [("gercek_yuzde", "Gerçek çarpan (veri üretici)", GERCEK_RENK),
               (SECILEN, f"Model: {SECILEN}", gorsel.IL_RENKLERI["Çanakkale"]),
               ("eda_naif_yuzde", "EDA: tek değişkenli karşılaştırma", gorsel.IL_RENKLERI["İstanbul"])]
    for k, (sutun, ad, renk) in enumerate(seriler):
        ax.barh(y + (1 - k) * (h + 0.02), t[sutun], height=h, color=renk, label=ad)
    ax.axvline(0, color=gorsel.NOTR, linewidth=1)
    ax.set_yticks(y, [f"{o}  {k}" for o, k in zip(t["ozellik"], t["karsilastirma"])])
    ax.set_ylim(-0.6, len(t) - 0.4)
    ax.set_xlabel("Kiraya etkisi (%)")
    ax.set_title("Model, özelliklerin gerçek etkisini buluyor mu?")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right", fontsize=9)
    return gorsel.kaydet(fig, "14_ogrenilen_ve_gercek_etkiler", KAYNAK)


def g15_ornek(aciklayici: Aciklayici, ilan: pd.DataFrame, ad: str, ust_n: int = 6) -> Path:
    ac = aciklayici.acikla(ilan)
    satir = ilan.iloc[0]
    gosterilen, kalan = ac.katkilar[:ust_n], ac.katkilar[ust_n:]
    adimlar = [(f"{k.grup}: {k.deger}", k.tl, k.yuzde) for k in gosterilen]
    if kalan:
        diger_tl = sum(k.tl for k in kalan)
        diger_yuzde = (np.prod([k.carpan for k in kalan]) - 1) * 100
        adimlar.append((f"Diğer {len(kalan)} özellik", diger_tl, diger_yuzde))

    fig, ax = plt.subplots(figsize=(9.5, 0.55 * (len(adimlar) + 3) + 1.3))
    etiketler = [f"Başlangıç: {ac.baz_etiketi}"] + [a[0] for a in adimlar] + ["Tahmini adil kira"]
    y = np.arange(len(etiketler))[::-1]
    ax.barh(y[0], ac.baz_tl, height=0.6, color=gorsel.NOTR)
    ax.text(ac.baz_tl, y[0], f"  {gorsel.tl(ac.baz_tl)} TL", va="center", fontsize=9, color=gorsel.METIN)
    mevcut = ac.baz_tl
    ax_pay = max(float(satir["kira"]), ac.tahmin_tl, ac.baz_tl) * 0.012
    for yi, (_, tl_, yuzde) in zip(y[1:-1], adimlar):
        sol = min(mevcut, mevcut + tl_)
        ax.barh(yi, abs(tl_), left=sol, height=0.6, color=ARTI if tl_ >= 0 else EKSI)
        ax.text(max(mevcut, mevcut + tl_) + ax_pay, yi, f"{'+' if tl_ >= 0 else '−'}{gorsel.tl(abs(tl_))} TL  ({yuzde:+.1f}%)",
                va="center", fontsize=8.5, color=gorsel.METIN_IKINCIL, zorder=4,
                bbox=dict(boxstyle="square,pad=0.15", facecolor="white", edgecolor="none"))
        mevcut += tl_
    ax.barh(y[-1], ac.tahmin_tl, height=0.6, color=gorsel.METIN)
    ax.text(ac.tahmin_tl, y[-1], f"  {gorsel.tl(ac.tahmin_tl)} TL", va="center", fontsize=9,
            color=gorsel.METIN, fontweight="bold")

    fiyat = float(satir["kira"])
    ax.axvline(fiyat, color=gorsel.METIN, linestyle="--", linewidth=1, zorder=1)
    fark = float(fiyat_farki_yuzde(fiyat, ac.tahmin_tl))
    sinif = SINIF_ADLARI[int(uyari_sinifi(fiyat, ac.tahmin_tl))]
    ax.text(fiyat, y[0] + 0.75, f"İlan fiyatı {gorsel.tl(fiyat)} TL\nfark {fark:+.1f}% → {sinif}",
            ha="center", va="bottom", fontsize=9, color=gorsel.METIN, zorder=4,
            bbox=dict(boxstyle="square,pad=0.2", facecolor="white", edgecolor="none"))
    ax.set_yticks(y, etiketler)
    ax.set_ylim(y[-1] - 0.7, y[0] + 1.9)
    ax.set_xlim(0, max(fiyat, ac.tahmin_tl, ac.baz_tl, mevcut) * 1.32)
    ax.xaxis.set_major_formatter(gorsel.tl)
    ax.set_xlabel("Aylık kira (TL)")
    ax.grid(axis="y", visible=False)
    baslik = (f"Neden bu fiyat?  {satir['ilce']}, {satir['il']} · {satir['oda_sayisi']} · "
              f"{int(satir['brut_m2'])} m² · {satir['ev_tipi']}")
    ax.set_title(baslik, fontsize=11)
    return gorsel.kaydet(fig, ad, "Kaynak: sentetik veri; mavi: fiyatı artıran, kırmızı: azaltan özellik. "
                                  "Katkılar aynı ilçedeki ortalama ilana göredir (SHAP).")


def ornek_ilanlar(df: pd.DataFrame) -> list[pd.DataFrame]:
    """Rapor için iki temsilî ilan: Çanakkale Merkez'de fazla fiyatlı eşyalı öğrenci evi ve
    İstanbul Üsküdar'da adil fiyatlı eski bir daire."""
    a = df[(df["il"] == "Çanakkale") & (df["ilce"] == "Merkez") & (df["ev_tipi"] == "Daire")
           & (df["oda_sayisi"] == "1+1") & df["fazla_fiyatli"] & (df["esyali"] == 1)].sort_values("ilan_id").head(1)
    b = df[(df["il"] == "İstanbul") & (df["ilce"] == "Üsküdar") & (df["ev_tipi"] == "Daire")
           & ~df["fazla_fiyatli"] & (df["bina_yasi"] > 20)].sort_values("ilan_id").head(1)
    return [a, b]


def main() -> None:
    parser = argparse.ArgumentParser(description="SHAP açıklanabilirlik analizi.")
    parser.add_argument("--veri", type=Path, default=config.SENTETIK_VERI_DOSYASI)
    args = parser.parse_args()

    gorsel.stil_uygula()
    pd.set_option("display.width", 180)
    referans = vu.referans_yukle()
    ham = pd.read_csv(args.veri, encoding="utf-8-sig")
    df = oz.ozellik_hazirla(ham, referans)

    tum = mk.modelleri_olustur()
    secilen = clone(tum[SECILEN]).fit(df, df[config.HEDEF_SUTUN])
    yedek = clone(tum[YEDEK]).fit(df, df[config.HEDEF_SUTUN])
    aciklayici = Aciklayici(secilen, df)

    onem = global_onem(aciklayici, yedek, df)
    print("== Global önem: tahmini ortalama oynatma (%) ==")
    print(onem.round(1).to_string())

    tablo = etki_tablosu({SECILEN: secilen, YEDEK: yedek}, ham, referans)
    print("\n== Öğrenilen etkiler ve gerçek çarpanlar (%) ==")
    print(tablo.round(1).to_string(index=False))
    for ad in [SECILEN, YEDEK]:
        print(f"Ortalama mutlak hata (puan) — {ad}: {tablo[f'{ad} hata (puan)'].abs().mean():.2f}")
    naif_hata = (tablo["eda_naif_yuzde"] - tablo["gercek_yuzde"]).abs().mean()
    print(f"Ortalama mutlak hata (puan) — EDA naif: {naif_hata:.2f}")
    ETKI_DOSYASI.parent.mkdir(parents=True, exist_ok=True)
    tablo.round(3).to_csv(ETKI_DOSYASI, index=False, encoding="utf-8-sig")

    yollar = [g13_global_onem(onem), g14_etki_karsilastirma(tablo)]
    for i, ilan in enumerate(ornek_ilanlar(df), start=1):
        ac = aciklayici.acikla(ilan)
        print(f"\n== Örnek {i}: ilan {int(ilan['ilan_id'].iloc[0])} — fiyat {ilan['kira'].iloc[0]} TL, "
              f"tahmin {ac.tahmin_tl:,.0f} TL, gerçek adil {ilan['adil_kira'].iloc[0]} TL ==")
        print(f"  Başlangıç: {ac.baz_etiketi} = {ac.baz_tl:,.0f} TL")
        for k in ac.katkilar:
            print(f"  {k.grup:11s} {k.deger:28s} {k.yuzde:+6.1f}%  {k.tl:+9,.0f} TL")
        yollar.append(g15_ornek(aciklayici, ilan, f"15_ornek_aciklama_{i}"))
    print(f"\nEtki tablosu -> {ETKI_DOSYASI}")
    print(f"{len(yollar)} grafik -> {gorsel.FIGUR_KLASORU}")


if __name__ == "__main__":
    main()
