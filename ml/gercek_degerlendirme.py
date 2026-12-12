"""Modelin elle toplanan gerçek ilanlardaki başarısı.

Gerçek ilanlarda "adil kira" bilinmez; yalnızca ev sahibinin istediği fiyat
görülür. Bu yüzden ölçü, ilan fiyatı ile model tahmini arasındaki farktır
(sentetik testteki MAPE_ilan ile aynı tanım). Kıyas için naif taban
(ilçe m² kirası × brüt m²) da hesaplanır.

Çıktılar:
    docs/gercek_ilan_sonuclari.csv   ilan bazında tahmin ve fark
    docs/gercek_ilce_ozeti.csv       ilçe bazında özet
    docs/figurler/19_gercek_ilan_tahmin.png
    docs/figurler/20_gercek_ilce_fark.png

Kullanım:
    python -m ml.gercek_degerlendirme
"""
from __future__ import annotations

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ml import config
from ml import kesifsel_analiz as gorsel
from ml.ilan_ayristir import CIKTI_DOSYASI as GERCEK_VERI
from ml.ozellikler import ozellik_hazirla
from ml.uyari import SINIF_ADLARI, fiyat_farki_yuzde, uyari_sinifi
from ml.veri_uretici import referans_yukle

MODEL_DOSYASI = config.PROJE_KOKU / "models" / "kira_modeli.joblib"
SONUC_DOSYASI = config.PROJE_KOKU / "docs" / "gercek_ilan_sonuclari.csv"
OZET_DOSYASI = config.PROJE_KOKU / "docs" / "gercek_ilce_ozeti.csv"
SENTETIK_SONUCLAR = config.PROJE_KOKU / "docs" / "model_sonuclari.csv"
SECILEN = "Doğrusal regresyon (log, Huber)"
NAIF = "Naif taban (ilçe m² × m²)"
SINIF_RENKLERI = [gorsel.DURUM_RENKLERI["uygun"], gorsel.DURUM_RENKLERI["biraz"], gorsel.DURUM_RENKLERI["yuksek"]]
SINIF_ISARETLERI = ["o", "s", "^"]


def degerlendir(ilanlar: pd.DataFrame, model, referans: dict) -> pd.DataFrame:
    """Her ilan için model ve naif tahmini, fark (%) ve uyarı sınıfı."""
    ozellik = ozellik_hazirla(ilanlar[config.OZELLIK_SUTUNLARI], referans)
    df = ilanlar.copy()
    df["tahmin"] = np.round(model.predict(ozellik), -1)
    df["naif_tahmin"] = ozellik["ilce_ref_m2"] * ozellik["brut_m2"]
    df["fark_yuzde"] = fiyat_farki_yuzde(df["kira"], df["tahmin"])
    df["naif_fark_yuzde"] = fiyat_farki_yuzde(df["kira"], df["naif_tahmin"])
    df["uyari"] = [SINIF_ADLARI[s] for s in uyari_sinifi(df["kira"], df["tahmin"])]
    return df


def _ape(kira: pd.Series, tahmin: pd.Series) -> pd.Series:
    """Sentetik testteki MAPE_ilan ile aynı: |tahmin − ilan| / ilan."""
    return (tahmin - kira).abs() / kira * 100


def ozet(df: pd.DataFrame) -> dict:
    ape, naif_ape = _ape(df["kira"], df["tahmin"]), _ape(df["kira"], df["naif_tahmin"])
    return {
        "ilan_sayisi": len(df),
        "MAPE_ilan_model": ape.mean(),
        "MdAPE_ilan_model": ape.median(),
        "MAPE_ilan_naif": naif_ape.mean(),
        "MdAPE_ilan_naif": naif_ape.median(),
        "ilan_tahminin_yuzde10_icinde": (ape <= 10).mean() * 100,
        "medyan_fark_yuzde": df["fark_yuzde"].median(),
        **{f"uyari_{ad}": int((df["uyari"] == ad).sum()) for ad in SINIF_ADLARI},
    }


def ilce_ozeti(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("ilce")
    tablo = pd.DataFrame({
        "ilan_sayisi": g.size(),
        "referans_m2": g["naif_tahmin"].sum() / g["brut_m2"].sum(),
        "ilan_m2_kira_medyan": g.apply(lambda d: (d["kira"] / d["brut_m2"]).median(), include_groups=False),
        "medyan_fark_yuzde": g["fark_yuzde"].median(),
        "medyan_mutlak_fark_yuzde": g["fark_yuzde"].apply(lambda s: s.abs().median()),
        "model_yuksek_tahmin_orani": g["fark_yuzde"].apply(lambda s: (s < 0).mean() * 100),
    })
    return tablo.sort_values("medyan_fark_yuzde").round(1)


# --- Grafikler ---------------------------------------------------------------
def g19_ilan_tahmin(df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(7.5, 6.2))
    ust = max(df["kira"].max(), df["tahmin"].max()) * 1.08
    alt = min(df["kira"].min(), df["tahmin"].min()) * 0.9
    x = np.linspace(alt, ust, 50)
    ax.fill_between(x, x * 0.9, x * 1.1, color=gorsel.IZGARA, alpha=0.7, linewidth=0,
                    label="İlan fiyatı tahminin ±%10 içinde")
    ax.plot(x, x, color=gorsel.NOTR, linewidth=1, linestyle="--")
    for ad, renk, isaret in zip(SINIF_ADLARI, SINIF_RENKLERI, SINIF_ISARETLERI):
        d = df[df["uyari"] == ad]
        ax.scatter(d["tahmin"], d["kira"], s=46, color=renk, marker=isaret,
                   edgecolor="white", linewidth=1, label=f"{ad} ({len(d)})", zorder=3)
    ax.set_xlim(alt, ust)
    ax.set_ylim(alt, ust)
    ax.xaxis.set_major_formatter(gorsel.tl)
    ax.yaxis.set_major_formatter(gorsel.tl)
    ax.set_xlabel("Model tahmini (TL / ay)")
    ax.set_ylabel("İlan fiyatı (TL / ay)")
    ax.set_title("Gerçek ilanlarda ilan fiyatı ve model tahmini")
    ax.text(ust * 0.97, ust * 0.985, "çizginin üstü: ilan tahminden pahalı", ha="right", va="top",
            fontsize=8, color=gorsel.METIN_IKINCIL)
    ax.legend(loc="lower right", fontsize=9)
    gorsel.kaydet(fig, "19_gercek_ilan_tahmin",
                  f"Kaynak: elle derlenen {len(df)} kiralık ilan, Çanakkale, Aralık 2026; "
                  "model yalnızca sentetik veriyle eğitildi")


def g20_ilce_fark(df: pd.DataFrame, ozet_tablo: pd.DataFrame) -> None:
    sira = ozet_tablo.index.tolist()
    fig, ax = plt.subplots(figsize=(8, 0.75 * len(sira) + 1.6))
    ax.axvspan(-10, 10, color=gorsel.IZGARA, alpha=0.7, linewidth=0)
    ax.axvline(0, color=gorsel.NOTR, linewidth=1)
    rng = np.random.default_rng(0)
    for y, ilce in enumerate(sira):
        f = df.loc[df["ilce"] == ilce, "fark_yuzde"].clip(upper=55)
        ax.scatter(f, y + rng.uniform(-0.12, 0.12, len(f)), s=30, color=gorsel.IL_RENKLERI["Çanakkale"],
                   alpha=0.75, edgecolor="white", linewidth=0.8, zorder=3)
        m = ozet_tablo.loc[ilce, "medyan_fark_yuzde"]
        ax.plot([m, m], [y - 0.3, y + 0.3], color=gorsel.METIN, linewidth=2.5, zorder=4)
        ax.text(64, y, f"medyan %{m:+.0f}", va="center", fontsize=9, color=gorsel.METIN)
    ax.set_yticks(range(len(sira)), [f"{i} (n={int(ozet_tablo.loc[i, 'ilan_sayisi'])})" for i in sira])
    ax.set_xlim(-45, 82)
    ax.set_ylim(-0.6, len(sira) - 0.4)
    ax.set_xlabel("İlan fiyatı − model tahmini (%)   ← model pahalı buluyor  |  model ucuz buluyor →")
    ax.set_title("İlçelere göre fark: model referanstaki ilçe farkını abartıyor")
    ax.grid(axis="y", visible=False)
    gorsel.kaydet(fig, "20_gercek_ilce_fark",
                  "Kaynak: elle derlenen gerçek ilanlar; gri bant ±%10; kalın çizgi ilçe medyanı; "
                  "%55'in üstündeki değerler grafiğin kenarında gösterildi")


def main() -> None:
    gorsel.stil_uygula()
    referans = referans_yukle()
    ilanlar = pd.read_csv(GERCEK_VERI, encoding="utf-8-sig")
    df = degerlendir(ilanlar, joblib.load(MODEL_DOSYASI), referans)

    df.drop(columns=["ilan_id"]).to_csv(SONUC_DOSYASI, index=False, encoding="utf-8-sig")
    ilceler = ilce_ozeti(df)
    ilceler.to_csv(OZET_DOSYASI, encoding="utf-8-sig")
    g19_ilan_tahmin(df)
    g20_ilce_fark(df, ilceler)

    sentetik = pd.read_csv(SENTETIK_SONUCLAR, encoding="utf-8-sig").set_index("model")
    s = ozet(df)
    print(f"Gerçek ilan: {s['ilan_sayisi']}")
    print(f"MAPE_ilan  model %{s['MAPE_ilan_model']:.1f} (medyan %{s['MdAPE_ilan_model']:.1f})"
          f" | naif %{s['MAPE_ilan_naif']:.1f} (medyan %{s['MdAPE_ilan_naif']:.1f})")
    print(f"Sentetik test MAPE_ilan: model %{sentetik.loc[SECILEN, 'MAPE_ilan']:.1f}"
          f" | naif %{sentetik.loc[NAIF, 'MAPE_ilan']:.1f}")
    print(f"±%10 içinde: %{s['ilan_tahminin_yuzde10_icinde']:.0f} | medyan fark %{s['medyan_fark_yuzde']:+.1f}")
    print("Uyarılar:", {ad: s[f'uyari_{ad}'] for ad in SINIF_ADLARI})
    print(ilceler.to_string())


if __name__ == "__main__":
    main()
