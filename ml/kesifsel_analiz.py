"""Keşifsel veri analizi (EDA): sentetik ilan verisinin grafikleri ve özet tabloları.

Grafikler `docs/figurler/` klasörüne PNG olarak kaydedilir (rapora doğrudan eklenebilir).
Özet istatistikler ekrana yazdırılır.

Kullanım:
    python -m ml.kesifsel_analiz
    python -m ml.kesifsel_analiz --veri data/processed/sentetik_ilanlar.csv
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # ekran açmadan dosyaya çiz
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ml import config
from ml.veri_uretici import referans_yukle

FIGUR_KLASORU = config.PROJE_KOKU / "docs" / "figurler"

# --- Görsel stil -------------------------------------------------------------
# Her il her grafikte aynı rengi alır (renk kategoriye bağlıdır, sıraya değil).
IL_RENKLERI = {"Çanakkale": "#257de0", "İstanbul": "#f47230"}
NOTR = "#8a8a8a"
METIN = "#191919"
METIN_IKINCIL = "#666666"
IZGARA = "#e6e6e6"
DURUM_RENKLERI = {"uygun": "#0aac23", "biraz": "#fbb315", "yuksek": "#dc3c3d"}

IL_SIRASI = ["Çanakkale", "İstanbul"]
OZELLIK_ADLARI = {
    "asansor": "Asansör",
    "otopark": "Otopark",
    "esyali": "Eşyalı",
    "site_icerisinde": "Site içi",
    "balkon": "Balkon",
}
YAS_GRUPLARI = [(-1, 5, "0–5"), (5, 10, "6–10"), (10, 20, "11–20"), (20, 30, "21–30"), (30, 200, "30+")]


def stil_uygula() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans",      # Türkçe karakterleri destekler
        "font.size": 10,
        "axes.edgecolor": IZGARA,
        "axes.labelcolor": METIN_IKINCIL,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.titlecolor": METIN,
        "axes.titlelocation": "left",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": IZGARA,
        "grid.linewidth": 0.8,
        "axes.axisbelow": True,
        "xtick.color": METIN_IKINCIL,
        "ytick.color": METIN_IKINCIL,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "legend.frameon": False,
        "figure.dpi": 110,
        "savefig.dpi": 200,
        "savefig.bbox": "tight",
        "figure.facecolor": "white",
    })


def tl(x: float, _pos=None) -> str:
    """12500 -> '12.500' (Türkçe binlik ayırıcı)."""
    return f"{x:,.0f}".replace(",", ".")


VARSAYILAN_KAYNAK = "Kaynak: sentetik veri (Emlakjet Kasım 2026 ilçe m² kiralarıyla ayarlı), n = 4.000 ilan"


def kaydet(fig: plt.Figure, ad: str, kaynak_notu: str | None = VARSAYILAN_KAYNAK) -> Path:
    if kaynak_notu:
        yuk = fig.get_size_inches()[1]
        fig.text(0.0, -0.25 / yuk, kaynak_notu, fontsize=8, color=METIN_IKINCIL, ha="left", va="top")
    FIGUR_KLASORU.mkdir(parents=True, exist_ok=True)
    yol = FIGUR_KLASORU / f"{ad}.png"
    fig.savefig(yol)
    plt.close(fig)
    return yol


# --- Veri hazırlama ----------------------------------------------------------
def veri_hazirla(df: pd.DataFrame, referans: dict) -> pd.DataFrame:
    df = df.copy()
    df["m2_kira"] = df["kira"] / df["brut_m2"]
    ref = {(il, ilce): v for il, d in referans["iller"].items() for ilce, v in d["ilceler"].items()}
    df["ilce_ref_m2"] = [ref[(il, ilce)] for il, ilce in zip(df["il"], df["ilce"])]
    # Göreli m² kira: konumun etkisini ayıklar (1.00 = ilçe ortalaması)
    df["goreli_m2_kira"] = df["m2_kira"] / df["ilce_ref_m2"]
    df["fiyat_farki_yuzde"] = (df["kira"] / df["adil_kira"] - 1) * 100
    df["yas_grubu"] = pd.cut(df["bina_yasi"], bins=[a for a, _, _ in YAS_GRUPLARI] + [YAS_GRUPLARI[-1][1]],
                             labels=[e for _, _, e in YAS_GRUPLARI])
    return df


# --- Grafikler ---------------------------------------------------------------
def g01_kira_dagilimi(df: pd.DataFrame) -> Path:
    fig, eksenler = plt.subplots(1, 2, figsize=(11, 4))
    for ax, il in zip(eksenler, IL_SIRASI):
        alt = df[df["il"] == il]["kira"]
        ust = alt.quantile(0.99)
        ax.hist(alt[alt <= ust], bins=40, color=IL_RENKLERI[il], edgecolor="white", linewidth=0.6)
        med = alt.median()
        ax.axvline(med, color=METIN, linewidth=1.2, linestyle="--")
        ax.text(med, ax.get_ylim()[1] * 0.95, f"  medyan {tl(med)} TL", color=METIN, fontsize=9, va="top")
        ax.set_title(f"{il}  (n = {tl(len(alt))})")
        ax.set_xlabel("Aylık kira (TL)")
        ax.xaxis.set_major_formatter(tl)
        ax.grid(axis="x", visible=False)
    eksenler[0].set_ylabel("İlan sayısı")
    fig.suptitle("Aylık kira dağılımı (en pahalı %1 gösterilmedi)", x=0.0, ha="left", fontweight="bold", fontsize=13)
    fig.tight_layout()
    return kaydet(fig, "01_kira_dagilimi")


def _ilce_cubuklari(ax, df_il: pd.DataFrame, renk: str) -> None:
    ozet = (df_il.groupby("ilce")
            .agg(medyan=("m2_kira", "median"), ref=("ilce_ref_m2", "first"), n=("kira", "size"))
            .sort_values("medyan"))
    y = np.arange(len(ozet))
    ax.barh(y, ozet["medyan"], height=0.62, color=renk, label="Sentetik ilan fiyatı (medyan)")
    ax.scatter(ozet["ref"], y, marker="|", s=160, linewidths=2.2, color=METIN, zorder=3,
               label="Emlakjet referansı")
    ax.set_yticks(y, [f"{i}  ({n})" for i, n in zip(ozet.index, ozet["n"])])
    for yi, v in zip(y, ozet["medyan"]):
        ax.text(v + ozet["medyan"].max() * 0.015, yi, tl(v), va="center", fontsize=8, color=METIN_IKINCIL)
    ax.set_xlabel("m² başına aylık kira (TL)")
    ax.set_ylim(-0.6, len(ozet) - 0.4)
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right")


def g02_canakkale_ilceler(df: pd.DataFrame) -> Path:
    fig, ax = plt.subplots(figsize=(8, 4.2))
    _ilce_cubuklari(ax, df[df["il"] == "Çanakkale"], IL_RENKLERI["Çanakkale"])
    ax.set_title("Çanakkale: ilçelere göre m² kira  (parantez içi: ilan sayısı)")
    return kaydet(fig, "02_canakkale_ilce_m2_kira")


def g03_istanbul_ilceler(df: pd.DataFrame) -> Path:
    fig, ax = plt.subplots(figsize=(8, 10))
    _ilce_cubuklari(ax, df[df["il"] == "İstanbul"], IL_RENKLERI["İstanbul"])
    ax.set_title("İstanbul: ilçelere göre m² kira  (parantez içi: ilan sayısı)")
    return kaydet(fig, "03_istanbul_ilce_m2_kira")


def g04_oda_kira(df: pd.DataFrame) -> Path:
    fig, eksenler = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, il in zip(eksenler, IL_SIRASI):
        alt = df[df["il"] == il]
        veriler = [alt.loc[alt["oda_sayisi"] == o, "kira"] for o in config.ODA_SAYILARI]
        kutu = ax.boxplot(veriler, tick_labels=config.ODA_SAYILARI, widths=0.5, patch_artist=True,
                          showfliers=False, medianprops={"color": METIN, "linewidth": 1.4},
                          whiskerprops={"color": NOTR}, capprops={"color": NOTR},
                          boxprops={"edgecolor": "white"})
        for p in kutu["boxes"]:
            p.set_facecolor(IL_RENKLERI[il])
        for i, v in enumerate(veriler, start=1):
            ax.text(i + 0.3, v.median(), tl(v.median()), fontsize=8, va="center", color=METIN_IKINCIL)
        ax.set_title(il)
        ax.set_xlabel("Oda sayısı")
        ax.set_ylim(bottom=0)
        ax.yaxis.set_major_formatter(tl)
        ax.grid(axis="x", visible=False)
    eksenler[0].set_ylabel("Aylık kira (TL)")
    fig.suptitle("Oda sayısına göre kira  (kutu: %25–%75, çizgi: medyan; aykırı değerler gizli)",
                 x=0.0, ha="left", fontweight="bold", fontsize=13)
    fig.tight_layout()
    return kaydet(fig, "04_oda_sayisina_gore_kira")


def g05_m2_kira(df: pd.DataFrame) -> Path:
    fig, ax = plt.subplots(figsize=(8.5, 5))
    for il in IL_SIRASI:
        alt = df[df["il"] == il]
        ax.scatter(alt["brut_m2"], alt["kira"], s=9, alpha=0.35, color=IL_RENKLERI[il],
                   edgecolors="none", label=il)
        # Eğilim çizgisi (doğrusal)
        a, b = np.polyfit(alt["brut_m2"], alt["kira"], 1)
        x = np.array([alt["brut_m2"].min(), alt["brut_m2"].max()])
        ax.plot(x, a * x + b, color=IL_RENKLERI[il], linewidth=2)
        ax.text(x[1] + 3, a * x[1] + b, f"{il}\n≈ {tl(a)} TL / m²", fontsize=9, color=METIN, va="center")
    ax.set_xlim(right=df["brut_m2"].max() + 45)
    ax.set_ylim(0, df["kira"].quantile(0.995))
    ax.set_title("Brüt m² ve kira ilişkisi")
    ax.set_xlabel("Brüt alan (m²)")
    ax.set_ylabel("Aylık kira (TL)")
    ax.yaxis.set_major_formatter(tl)
    ax.legend(loc="upper left", markerscale=2.5)
    return kaydet(fig, "05_m2_kira_iliskisi")


def ozellik_etkisi_tablosu(df: pd.DataFrame) -> pd.DataFrame:
    """Her özellik için 'var' ve 'yok' ilanların göreli m² kira medyanları arasındaki fark (%).

    Ham fark: doğrudan m² kira karşılaştırması (konum ve diğer özellikler karışık).
    Göreli fark: ilçe etkisi ayıklanmış m² kira karşılaştırması.
    """
    satirlar = []
    for il in IL_SIRASI:
        alt = df[df["il"] == il]
        for s, ad in OZELLIK_ADLARI.items():
            var, yok = alt[alt[s]], alt[~alt[s]]
            satirlar.append({
                "il": il, "ozellik": ad, "var_orani_yuzde": alt[s].mean() * 100,
                "ham_fark_yuzde": (var["m2_kira"].median() / yok["m2_kira"].median() - 1) * 100,
                "goreli_fark_yuzde": (var["goreli_m2_kira"].median() / yok["goreli_m2_kira"].median() - 1) * 100,
            })
    return pd.DataFrame(satirlar)


def g06_ozellik_etkisi(tablo: pd.DataFrame) -> Path:
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    ozellikler = list(OZELLIK_ADLARI.values())
    y = np.arange(len(ozellikler))
    h = 0.36
    for k, il in enumerate(IL_SIRASI):
        alt = tablo[tablo["il"] == il].set_index("ozellik").loc[ozellikler]
        yk = y + (k - 0.5) * (h + 0.04)
        ax.barh(yk, alt["goreli_fark_yuzde"], height=h, color=IL_RENKLERI[il], label=il)
        for yi, v in zip(yk, alt["goreli_fark_yuzde"]):
            ax.text(v + (0.6 if v >= 0 else -0.6), yi, f"{v:+.1f}%", va="center",
                    ha="left" if v >= 0 else "right", fontsize=8, color=METIN_IKINCIL)
    ax.axvline(0, color=NOTR, linewidth=1)
    ax.set_xlim(left=min(-5, tablo["goreli_fark_yuzde"].min() - 4))
    ax.set_yticks(y, ozellikler)
    ax.invert_yaxis()
    ax.set_xlabel("Özelliği olan ilanların m² kirası, olmayanlara göre (%)  — ilçe etkisi ayıklanmış")
    ax.set_title("Hangi özellik m² kirayı ne kadar artırıyor?")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right")
    return kaydet(fig, "06_ozellik_etkisi")


def g07_bina_yasi(df: pd.DataFrame) -> Path:
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    gruplar = [e for _, _, e in YAS_GRUPLARI]
    x = np.arange(len(gruplar))
    w = 0.36
    for k, il in enumerate(IL_SIRASI):
        alt = df[df["il"] == il].groupby("yas_grubu", observed=False)["goreli_m2_kira"].median().loc[gruplar]
        xk = x + (k - 0.5) * (w + 0.04)
        ax.bar(xk, alt.values, width=w, color=IL_RENKLERI[il], label=il)
        for xi, v in zip(xk, alt.values):
            ax.text(xi, v + 0.01, f"{v:.2f}", ha="center", fontsize=8, color=METIN_IKINCIL)
    ax.axhline(1.0, color=METIN, linewidth=1, linestyle="--")
    ax.text(len(gruplar) - 0.5, 1.005, "ilçe ortalaması", fontsize=8, color=METIN, ha="right", va="bottom")
    ax.set_xticks(x, gruplar)
    ax.set_ylim(0.6, max(1.25, ax.get_ylim()[1]))
    ax.set_xlabel("Bina yaşı (yıl)")
    ax.set_ylabel("Göreli m² kira (1 = ilçe ortalaması)")
    ax.set_title("Bina yaşına göre m² kira (medyan)")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper right", ncols=2, bbox_to_anchor=(1, 1.12))
    return kaydet(fig, "07_bina_yasina_gore_m2_kira")


def g08_fiyat_sapmasi(df: pd.DataFrame) -> Path:
    fig, ax = plt.subplots(figsize=(9, 4.4))
    fark = df["fiyat_farki_yuzde"]
    kutular = np.arange(np.floor(fark.min() / 2.5) * 2.5, fark.max() + 2.5, 2.5)
    sayilar, kenarlar = np.histogram(fark, bins=kutular)
    merkezler = (kenarlar[:-1] + kenarlar[1:]) / 2
    renkler = [DURUM_RENKLERI["uygun"] if m <= config.UYARI_ESIGI_SARI else
               DURUM_RENKLERI["biraz"] if m <= config.UYARI_ESIGI_KIRMIZI else
               DURUM_RENKLERI["yuksek"] for m in merkezler]
    ax.bar(merkezler, sayilar, width=2.3, color=renkler)
    for esik in (config.UYARI_ESIGI_SARI, config.UYARI_ESIGI_KIRMIZI):
        ax.axvline(esik, color=METIN, linewidth=1, linestyle="--")

    n = len(df)
    oranlar = {
        "uygun": (fark <= config.UYARI_ESIGI_SARI).mean() * 100,
        "biraz": ((fark > config.UYARI_ESIGI_SARI) & (fark <= config.UYARI_ESIGI_KIRMIZI)).mean() * 100,
        "yuksek": (fark > config.UYARI_ESIGI_KIRMIZI).mean() * 100,
    }
    ust = sayilar.max()
    sari, kirmizi = config.UYARI_ESIGI_SARI, config.UYARI_ESIGI_KIRMIZI
    ax.text(sari - 1, ust * 1.02, f"Uygun (≤ %{sari:g})\nilanların %{oranlar['uygun']:.1f}'i", ha="right", va="bottom", fontsize=9, color=METIN)
    ax.text(kirmizi + 1, ust * 0.55, f"Biraz yüksek\n(%{sari:g}–{kirmizi:g})\n%{oranlar['biraz']:.1f}", ha="left", va="bottom", fontsize=9, color=METIN)
    ax.text(28, ust * 0.35, f"Yüksek (> %10)\nilanların %{oranlar['yuksek']:.1f}'i", ha="center", va="bottom", fontsize=9, color=METIN)
    ax.set_ylim(top=ust * 1.25)
    ax.set_title(f"İlan fiyatı, adil kiradan ne kadar sapıyor?  (n = {tl(n)})")
    ax.set_xlabel("Fiyat farkı = (ilan fiyatı − adil kira) / adil kira  (%)")
    ax.set_ylabel("İlan sayısı")
    ax.grid(axis="x", visible=False)
    return kaydet(fig, "08_fiyat_sapmasi")


def korelasyon_tablosu(df: pd.DataFrame) -> pd.Series:
    sutunlar = ["brut_m2", "bina_yasi", "bulundugu_kat", "toplam_kat",
                "asansor", "otopark", "esyali", "site_icerisinde", "balkon"]
    return df[sutunlar + ["kira"]].astype(float).corr(method="spearman")["kira"].drop("kira").sort_values()


def g09_korelasyon(df: pd.DataFrame) -> Path:
    kor = korelasyon_tablosu(df)
    adlar = {"brut_m2": "Brüt m²", "bina_yasi": "Bina yaşı", "bulundugu_kat": "Bulunduğu kat",
             "toplam_kat": "Toplam kat", **OZELLIK_ADLARI}
    fig, ax = plt.subplots(figsize=(8, 4.2))
    y = np.arange(len(kor))
    ax.barh(y, kor.values, height=0.6, color=["#dc3c3d" if v < 0 else "#257de0" for v in kor.values])
    for yi, v in zip(y, kor.values):
        ax.text(v + (0.015 if v >= 0 else -0.015), yi, f"{v:+.2f}", va="center",
                ha="left" if v >= 0 else "right", fontsize=8, color=METIN_IKINCIL)
    ax.axvline(0, color=NOTR, linewidth=1)
    ax.set_yticks(y, [adlar[s] for s in kor.index])
    ax.set_xlim(-0.35, 1.0)
    ax.set_xlabel("Spearman korelasyonu (kira ile)   mavi: pozitif, kırmızı: negatif")
    ax.set_title("Özelliklerin kira ile ilişkisi (her iki il birlikte)")
    ax.grid(axis="y", visible=False)
    return kaydet(fig, "09_kira_korelasyonu")


# --- Özet çıktısı ------------------------------------------------------------
def ozet_yazdir(df: pd.DataFrame, ozellik_tablo: pd.DataFrame) -> None:
    pd.set_option("display.width", 140)
    print(f"İlan sayısı: {len(df)}  |  Sütun sayısı: {df.shape[1]}")
    print(f"Eksik değer: {int(df[config.TUM_SUTUNLAR].isna().sum().sum())}")
    print(f"Tekrarlanan ilan_id: {int(df['ilan_id'].duplicated().sum())}")

    print("\n== Sayısal özellikler ==")
    print(df[["brut_m2", "bina_yasi", "bulundugu_kat", "toplam_kat", "kira", "m2_kira"]]
          .describe().round(1).to_string())

    print("\n== İl bazında kira (TL) ==")
    print(df.groupby("il")["kira"].describe(percentiles=[0.25, 0.5, 0.75]).round(0).to_string())

    print("\n== Kategorik dağılımlar (%) ==")
    for s in ["ev_tipi", "oda_sayisi", "isitma"]:
        print(pd.crosstab(df[s], df["il"], normalize="columns").mul(100).round(1).to_string(), "\n")

    print("== Oda sayısına göre medyan kira (TL) ==")
    print(df.pivot_table(index="oda_sayisi", columns="il", values="kira", aggfunc="median").to_string())

    print("\n== Ev tipine göre göreli m² kira (medyan) ==")
    print(df.pivot_table(index="ev_tipi", columns="il", values="goreli_m2_kira", aggfunc="median").round(3).to_string())

    print("\n== Isıtmaya göre göreli m² kira (medyan) ==")
    print(df.pivot_table(index="isitma", columns="il", values="goreli_m2_kira", aggfunc="median").round(3).to_string())

    print("\n== Bina yaşına göre göreli m² kira (medyan) ==")
    print(df.pivot_table(index="yas_grubu", columns="il", values="goreli_m2_kira",
                         aggfunc="median", observed=False).round(3).to_string())

    print("\n== Özellik etkisi (m² kira farkı, %) ==")
    print(ozellik_tablo.round(1).to_string(index=False))

    print("\n== Kira ile Spearman korelasyonu ==")
    print(korelasyon_tablosu(df).round(3).to_string())

    fark = df["fiyat_farki_yuzde"]
    print("\n== Fiyat farkı dağılımı ==")
    sari, kirmizi = config.UYARI_ESIGI_SARI, config.UYARI_ESIGI_KIRMIZI
    print(f"Uygun (≤%{sari:g}): %{(fark <= sari).mean() * 100:.1f}  |  "
          f"Biraz yüksek: %{((fark > sari) & (fark <= kirmizi)).mean() * 100:.1f}"
          f"  |  Yüksek (>%{kirmizi:g}): %{(fark > kirmizi).mean() * 100:.1f}")
    print(f"Etiket (fazla_fiyatli) oranı: %{df['fazla_fiyatli'].mean() * 100:.1f}")
    print(df.groupby("il")["fazla_fiyatli"].mean().mul(100).round(1).to_string())


def main() -> None:
    parser = argparse.ArgumentParser(description="Sentetik ilan verisinin keşifsel analizi.")
    parser.add_argument("--veri", type=Path, default=config.SENTETIK_VERI_DOSYASI)
    args = parser.parse_args()

    stil_uygula()
    df = veri_hazirla(pd.read_csv(args.veri, encoding="utf-8-sig"), referans_yukle())
    ozellik_tablo = ozellik_etkisi_tablosu(df)

    ozet_yazdir(df, ozellik_tablo)

    yollar = [
        g01_kira_dagilimi(df), g02_canakkale_ilceler(df), g03_istanbul_ilceler(df),
        g04_oda_kira(df), g05_m2_kira(df), g06_ozellik_etkisi(ozellik_tablo),
        g07_bina_yasi(df), g08_fiyat_sapmasi(df), g09_korelasyon(df),
    ]
    print(f"\n{len(yollar)} grafik kaydedildi -> {FIGUR_KLASORU}")


if __name__ == "__main__":
    main()
