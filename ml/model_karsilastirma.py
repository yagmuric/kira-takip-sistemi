"""Adil kira tahmini için model karşılaştırması.

Karşılaştırılan yöntemler
-------------------------
- Naif taban çizgisi : ilçe referans m² kirası × brüt m²  (model değil, kıyas noktası)
- Doğrusal (ham)     : Linear Regression, hedef = kira
- Doğrusal (log)     : Linear Regression, hedef = log(kira), log(m²) ve bina yaşı grupları
- Random Forest      : hedef = log(kira)
- LightGBM           : hedef = log(kira), kare hata kaybı
- LightGBM (medyan)  : hedef = log(kira), medyan (quantile 0.5) kaybı -> fazla fiyatlı ilanlara dayanıklı
- Doğrusal (log, Huber): log-doğrusal model, Huber kaybı -> fazla fiyatlı ilanlara dayanıklı
- Gürültüsüz formül  : veri üreticinin formülüyle, modelin göremediği "gizli kalite" gürültüsü hariç
                       hesaplanan adil kira (sadece sentetik veride; MAPE için ulaşılabilecek alt sınırı gösterir)

Değerlendirme
-------------
Veri %80 eğitim / %20 test olarak ayrılır (il bazında katmanlı). Eğitim kümesinde
5 katlı çapraz doğrulama yapılır, en iyi model buna göre seçilir ve test kümesinde raporlanır.

Model ilan fiyatını (`kira`) öğrenir ama amaç **adil kirayı** tahmin etmektir; bu yüzden
ana metrik tahminin `adil_kira`ya uzaklığıdır (MAPE). Uyarı sisteminin başarısı da
🔴 kararının `fazla_fiyatli` etiketiyle örtüşmesiyle (kesinlik / duyarlılık / F1) ölçülür.

Kullanım:
    python -m ml.model_karsilastirma
"""
from __future__ import annotations

import argparse
import json
import time
from datetime import date
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.base import BaseEstimator, RegressorMixin, clone
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import HuberRegressor, LinearRegression
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

from ml import config
from ml import kesifsel_analiz as gorsel
from ml import ozellikler as oz
from ml.uyari import SINIF_ADLARI as SINIFLAR, uyari_sinifi
from ml.veri_uretici import adil_kira_hesapla, referans_yukle

TOHUM = 42
TEST_ORANI = 0.20
KAT_SAYISI = 5
MODEL_KLASORU = config.PROJE_KOKU / "models"
SONUC_DOSYASI = config.PROJE_KOKU / "docs" / "model_sonuclari.csv"

FORMUL_ADI = "Gürültüsüz formül (kıyas)"
TABAN_ADLARI = {"Naif taban (ilçe m² × m²)", FORMUL_ADI}
MIN_TAHMIN = 1000.0  # TL; negatif / sıfır tahminler metrikleri bozmasın diye alt sınır


# --- Modeller ------------------------------------------------------------------
class NaifTaban(BaseEstimator, RegressorMixin):
    """Kira ≈ ilçe referans m² kirası × brüt m² × (eğitimdeki medyan düzeltme)."""

    def fit(self, X, y):
        self.katsayi_ = float(np.median(y / (X["ilce_ref_m2"] * X["brut_m2"])))
        return self

    def predict(self, X):
        return self.katsayi_ * X["ilce_ref_m2"].to_numpy() * X["brut_m2"].to_numpy()


def _log_hedef(model) -> TransformedTargetRegressor:
    return TransformedTargetRegressor(regressor=model, func=np.log, inverse_func=np.exp)


def _agac_on_isleme() -> ColumnTransformer:
    return ColumnTransformer([
        ("kat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1), oz.KATEGORIK_SUTUNLAR),
        ("say", "passthrough", oz.AGAC_SAYISAL),
    ])


def modelleri_olustur() -> dict[str, object]:
    dogrusal_ham = Pipeline([
        ("on", ColumnTransformer([
            ("kat", OneHotEncoder(drop="first", handle_unknown="ignore"), oz.DOGRUSAL_KATEGORIK),
            ("say", "passthrough", oz.DOGRUSAL_HAM_SAYISAL),
        ])),
        ("model", LinearRegression()),
    ])
    def log_dogrusal_on_isleme() -> ColumnTransformer:
        return ColumnTransformer([
            ("kat", OneHotEncoder(drop="first", handle_unknown="ignore"), oz.DOGRUSAL_KATEGORIK + ["yas_grubu"]),
            ("say", StandardScaler(), oz.DOGRUSAL_LOG_SAYISAL),
        ])

    dogrusal_log = _log_hedef(Pipeline([("on", log_dogrusal_on_isleme()), ("model", LinearRegression())]))
    dogrusal_log_huber = _log_hedef(Pipeline([
        ("on", log_dogrusal_on_isleme()),
        ("model", HuberRegressor(epsilon=1.35, alpha=1e-4, max_iter=2000)),
    ]))
    rf = _log_hedef(Pipeline([
        ("on", _agac_on_isleme()),
        ("model", RandomForestRegressor(n_estimators=400, min_samples_leaf=2, max_features=0.5,
                                        n_jobs=-1, random_state=TOHUM)),
    ]))
    # Hiperparametreler eğitim kümesinde 5 katlı ÇD ile küçük bir ızgarada seçildi
    # (num_leaves 7/15/31, min_child_samples 10/40, learning_rate 0.02/0.05; bkz. docs/model_karsilastirma.md)
    lgbm_ortak = dict(n_estimators=2000, learning_rate=0.02, num_leaves=7, min_child_samples=40,
                      subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=TOHUM, verbose=-1)
    lgbm = _log_hedef(Pipeline([("on", _agac_on_isleme()), ("model", LGBMRegressor(**lgbm_ortak))]))
    lgbm_medyan = _log_hedef(Pipeline([
        ("on", _agac_on_isleme()),
        ("model", LGBMRegressor(objective="quantile", alpha=0.5, **lgbm_ortak)),
    ]))
    return {
        "Naif taban (ilçe m² × m²)": NaifTaban(),
        "Doğrusal regresyon (ham)": dogrusal_ham,
        "Doğrusal regresyon (log)": dogrusal_log,
        "Doğrusal regresyon (log, Huber)": dogrusal_log_huber,
        "Random Forest": rf,
        "LightGBM": lgbm,
        "LightGBM (medyan kaybı)": lgbm_medyan,
    }


def teorik_ust_sinir(df: pd.DataFrame, referans: dict) -> np.ndarray:
    """Gizli kalite gürültüsü hariç adil kira (veri üreticinin kendi formülü)."""
    tablo = oz.ilce_referans_tablosu(referans)
    ham = np.array([adil_kira_hesapla(r, tablo[(r["il"], r["ilce"])]) for r in df.to_dict("records")])
    return ham * float(np.median(df["adil_kira"] / ham))


# --- Metrikler -----------------------------------------------------------------
def metrikler(df: pd.DataFrame, tahmin: np.ndarray) -> dict[str, float]:
    kira, adil = df["kira"].to_numpy(), df["adil_kira"].to_numpy()
    tahmin = np.maximum(np.asarray(tahmin, dtype=float), MIN_TAHMIN)
    gercek_kirmizi = df["fazla_fiyatli"].to_numpy()
    tahmin_sinif = uyari_sinifi(kira, tahmin)
    gercek_sinif = uyari_sinifi(kira, adil)
    kirmizi = tahmin_sinif == 2
    return {
        "MAPE_adil": float(np.mean(np.abs(tahmin - adil) / adil) * 100),
        "MAE_adil": float(np.mean(np.abs(tahmin - adil))),
        "sapma_adil": float(np.median(tahmin / adil - 1) * 100),   # + : sistematik yüksek tahmin
        "MAPE_ilan": float(np.mean(np.abs(tahmin - kira) / kira) * 100),
        "R2_log_adil": float(1 - np.sum((np.log(adil) - np.log(tahmin)) ** 2)
                             / np.sum((np.log(adil) - np.log(adil).mean()) ** 2)),
        "kesinlik": float(precision_score(gercek_kirmizi, kirmizi, zero_division=0)),
        "duyarlilik": float(recall_score(gercek_kirmizi, kirmizi, zero_division=0)),
        "F1": float(f1_score(gercek_kirmizi, kirmizi, zero_division=0)),
        "sinif_dogrulugu": float(np.mean(tahmin_sinif == gercek_sinif)),
    }


# --- Deney -----------------------------------------------------------------------
def capraz_dogrulama(modeller: dict, egitim: pd.DataFrame) -> pd.DataFrame:
    katlar = StratifiedKFold(n_splits=KAT_SAYISI, shuffle=True, random_state=TOHUM)
    satirlar = []
    for ad, model in modeller.items():
        for k, (e_idx, d_idx) in enumerate(katlar.split(egitim, egitim["il"])):
            e, d = egitim.iloc[e_idx], egitim.iloc[d_idx]
            m = clone(model).fit(e, e[config.HEDEF_SUTUN])
            satirlar.append({"model": ad, "kat": k, **metrikler(d, m.predict(d))})
    return pd.DataFrame(satirlar)


def test_degerlendirme(modeller: dict, egitim: pd.DataFrame, test: pd.DataFrame,
                       referans: dict) -> tuple[pd.DataFrame, dict, dict]:
    satirlar, tahminler, egitilmis = [], {}, {}
    for ad, model in modeller.items():
        bas = time.perf_counter()
        m = clone(model).fit(egitim, egitim[config.HEDEF_SUTUN])
        sure = time.perf_counter() - bas
        tahminler[ad] = m.predict(test)
        egitilmis[ad] = m
        satirlar.append({"model": ad, **metrikler(test, tahminler[ad]), "egitim_suresi_sn": sure,
                         "gecersiz_tahmin": int(np.sum(tahminler[ad] < MIN_TAHMIN))})
    ust = teorik_ust_sinir(test, referans)
    tahminler[FORMUL_ADI] = ust
    satirlar.append({"model": FORMUL_ADI, **metrikler(test, ust), "egitim_suresi_sn": np.nan, "gecersiz_tahmin": 0})
    return pd.DataFrame(satirlar), tahminler, egitilmis


# --- Grafikler -------------------------------------------------------------------
def g10_karsilastirma(test_sonuc: pd.DataFrame, en_iyi: str, test: pd.DataFrame) -> Path:
    tablo = test_sonuc.set_index("model")
    sira = tablo.sort_values("MAPE_adil", ascending=False).index
    fig, eksenler = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
    for ax, (sutun, baslik, bicim) in zip(eksenler, [
        ("MAPE_adil", "Adil kiradan ortalama sapma (MAPE, %)  — düşük iyi", "{:.1f}%"),
        ("F1", "🔴 uyarısının başarısı (F1)  — yüksek iyi", "{:.2f}"),
    ]):
        degerler = tablo.loc[sira, sutun]
        renkler = [gorsel.NOTR if m in TABAN_ADLARI else ("#1b64be" if m == en_iyi else gorsel.IL_RENKLERI["Çanakkale"])
                   for m in sira]
        y = np.arange(len(sira))
        ax.barh(y, degerler, height=0.6, color=renkler)
        for yi, v in zip(y, degerler):
            ax.text(v + degerler.max() * 0.015, yi, bicim.format(v), va="center", fontsize=8.5,
                    color=gorsel.METIN_IKINCIL)
        ax.set_yticks(y, sira)
        ax.set_xlim(0, degerler.max() * 1.18)
        ax.set_title(baslik.replace("🔴 ", "Kırmızı "), fontsize=11)
        ax.grid(axis="y", visible=False)
    fig.suptitle("Model karşılaştırması — test kümesi (gri: kıyas noktaları)", x=0.0, ha="left",
                 fontweight="bold", fontsize=13)
    fig.tight_layout()
    return gorsel.kaydet(fig, "10_model_karsilastirma", _kaynak(test))


def g11_tahmin_adil(test: pd.DataFrame, tahmin: np.ndarray, ad: str) -> Path:
    fig, ax = plt.subplots(figsize=(6.5, 6))
    for il in gorsel.IL_SIRASI:
        m = (test["il"] == il).to_numpy()
        ax.scatter(test.loc[m, "adil_kira"], tahmin[m], s=10, alpha=0.45, color=gorsel.IL_RENKLERI[il],
                   edgecolors="none", label=il)
    ust = np.quantile(test["adil_kira"], 0.995)
    x = np.array([0, ust])
    ax.fill_between(x, x * 0.9, x * 1.1, color=gorsel.IZGARA, alpha=0.7, label="±%10 bant", zorder=0)
    ax.plot(x, x, color=gorsel.METIN, linewidth=1, linestyle="--")
    ax.set_xlim(0, ust)
    ax.set_ylim(0, ust)
    ax.set_xlabel("Gerçek adil kira (TL)")
    ax.set_ylabel("Modelin tahmini (TL)")
    ax.xaxis.set_major_formatter(gorsel.tl)
    ax.yaxis.set_major_formatter(gorsel.tl)
    oran = np.mean(np.abs(tahmin / test["adil_kira"].to_numpy() - 1) <= 0.10) * 100
    ax.set_title(f"{ad}: tahmin ve adil kira\nilanların %{oran:.1f}'inde tahmin ±%10 bandında")
    ax.legend(loc="upper left", markerscale=2.5)
    return gorsel.kaydet(fig, "11_tahmin_ve_adil_kira", _kaynak(test))


def g12_karisiklik(test: pd.DataFrame, tahmin: np.ndarray, ad: str) -> Path:
    gercek = uyari_sinifi(test["kira"], test["adil_kira"])
    tahmin_sinif = uyari_sinifi(test["kira"], tahmin)
    km = confusion_matrix(gercek, tahmin_sinif, labels=[0, 1, 2])
    fig, ax = plt.subplots(figsize=(6.2, 5))
    ax.imshow(km, cmap=plt.matplotlib.colors.LinearSegmentedColormap.from_list(
        "mavi", ["#f4f8fe", "#84b9f3", "#1757ac"]))
    esik = km.max() * 0.55
    for i in range(3):
        for j in range(3):
            ax.text(j, i, f"{km[i, j]}\n%{km[i, j] / km[i].sum() * 100:.0f}", ha="center", va="center",
                    fontsize=10, color="white" if km[i, j] > esik else gorsel.METIN)
    ax.set_xticks(range(3), SINIFLAR)
    ax.set_yticks(range(3), SINIFLAR)
    ax.set_xlabel("Sistemin verdiği uyarı")
    ax.set_ylabel("Olması gereken uyarı (adil kiraya göre)")
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(f"{ad}: uyarı karışıklık matrisi\n(satır yüzdesi: o sınıftaki ilanların dağılımı)")
    return gorsel.kaydet(fig, "12_uyari_karisiklik_matrisi", _kaynak(test))


def _kaynak(test: pd.DataFrame) -> str:
    return f"Kaynak: sentetik veri, test kümesi n = {gorsel.tl(len(test))} ilan (eğitimde kullanılmadı)"


# --- Ana akış ---------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(description="Adil kira modellerini karşılaştırır.")
    parser.add_argument("--veri", type=Path, default=config.SENTETIK_VERI_DOSYASI)
    args = parser.parse_args()

    gorsel.stil_uygula()
    pd.set_option("display.width", 160)
    referans = referans_yukle()
    df = oz.ozellik_hazirla(pd.read_csv(args.veri, encoding="utf-8-sig"), referans)
    egitim, test = train_test_split(df, test_size=TEST_ORANI, stratify=df["il"], random_state=TOHUM)
    print(f"Eğitim: {len(egitim)}  |  Test: {len(test)}")

    modeller = modelleri_olustur()

    print(f"\n== {KAT_SAYISI} katlı çapraz doğrulama (eğitim kümesi) ==")
    cv = capraz_dogrulama(modeller, egitim)
    cv_ozet = cv.groupby("model", sort=False)[["MAPE_adil", "sapma_adil", "F1", "kesinlik", "duyarlilik"]].agg(["mean", "std"])
    print(cv_ozet.round(3).to_string())

    adaylar = cv[~cv["model"].isin(TABAN_ADLARI)].groupby("model")["MAPE_adil"].mean()
    en_iyi = adaylar.idxmin()
    print(f"\nÇapraz doğrulamaya göre en iyi model: {en_iyi}")

    print("\n== Test kümesi ==")
    test_sonuc, tahminler, egitilmis = test_degerlendirme(modeller, egitim, test, referans)
    print(test_sonuc.round(3).to_string(index=False))

    print("\n== En iyi modelin il bazında test sonucu ==")
    for il in gorsel.IL_SIRASI:
        m = (test["il"] == il).to_numpy()
        r = metrikler(test[m], tahminler[en_iyi][m])
        print(f"{il:10s} MAPE_adil={r['MAPE_adil']:.2f}%  F1={r['F1']:.3f}  "
              f"kesinlik={r['kesinlik']:.3f}  duyarlılık={r['duyarlilik']:.3f}")

    # Sonuçları kaydet
    SONUC_DOSYASI.parent.mkdir(parents=True, exist_ok=True)
    cv_ozet.columns = [f"cv_{a}_{b}" for a, b in cv_ozet.columns]
    test_sonuc.merge(cv_ozet.reset_index(), on="model", how="left").round(4).to_csv(
        SONUC_DOSYASI, index=False, encoding="utf-8-sig")

    yollar = [
        g10_karsilastirma(test_sonuc, en_iyi, test),
        g11_tahmin_adil(test, tahminler[en_iyi], en_iyi),
        g12_karisiklik(test, tahminler[en_iyi], en_iyi),
    ]

    # En iyi modeli tüm veriyle yeniden eğitip kaydet (backend bunu kullanacak)
    MODEL_KLASORU.mkdir(parents=True, exist_ok=True)
    son_model = clone(modeller[en_iyi]).fit(df, df[config.HEDEF_SUTUN])
    joblib.dump(son_model, MODEL_KLASORU / "kira_modeli.joblib")
    bilgi = {
        "model": en_iyi, "egitim_tarihi": date.today().isoformat(), "egitim_ilan_sayisi": len(df),
        "test_metrikleri": {k: round(v, 4) for k, v in metrikler(test, tahminler[en_iyi]).items()},
        "ozellik_modulu": "ml.ozellikler.ozellik_hazirla",
    }
    (MODEL_KLASORU / "kira_modeli_bilgi.json").write_text(json.dumps(bilgi, ensure_ascii=False, indent=2),
                                                           encoding="utf-8")
    print(f"\nSonuçlar -> {SONUC_DOSYASI}")
    print(f"{len(yollar)} grafik -> {gorsel.FIGUR_KLASORU}")
    print(f"Model -> {MODEL_KLASORU / 'kira_modeli.joblib'}")


if __name__ == "__main__":
    main()
