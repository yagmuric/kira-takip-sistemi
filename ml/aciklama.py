""""Neden bu fiyat?" açıklaması: tahmini adil kirayı özelliklerin katkılarına ayırır.

Yöntem
------
Seçilen model log(kira) üzerinde doğrusaldır:  log(tahmin) = b0 + Σ βj·xj
Böyle bir modelde SHAP değerleri (özellikler bağımsız varsayımıyla) kesin olarak hesaplanır:

    φj = βj · (xj − ortalama(xj))          (log uzayında)
    tahmin = baz · exp(Σ φj),   baz = exp(b0 + Σ βj·ortalama(xj))

`baz` (başlangıç noktası) iki şekilde seçilebilir:
- "ilce"  (varsayılan, kullanıcı ekranı): aynı ilçedeki ilanların ortalaması. İl ve ilçe m² kirası
          ilçe içinde sabit olduğundan konumun katkısı tam olarak sıfır olur ve listeden çıkar;
          kullanıcı "bu ilçedeki ortalama ilana göre neden daha pahalı / ucuz" sorusunun cevabını görür.
          Arka plan verisinde az ilanı olan ilçelerde (< MIN_ILCE_ORNEK) yedek olarak
          "bu ilçede, genel ortalama özelliklere sahip bir ev" kullanılır.
- "genel" : tüm verideki ortalama ilan (global SHAP; analiz ve önem sıralaması için).

Her özelliğin katkısı bir **çarpan**
olarak okunur: exp(φj) = 1.15 -> bu özellik tahmini %15 artırıyor.

TL karşılığı için katkılar büyükten küçüğe sırayla bazın üzerine çarpılır; böylece TL
katkılarının toplamı tam olarak (tahmin − baz) olur.

Tek sıcak kodlanmış sütunlar (ör. ev_tipi_Rezidans, ev_tipi_Müstakil Ev) tek bir özellik
grubunda toplanır; kullanıcı "Ev tipi: Rezidans" şeklinde tek satır görür.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.compose import TransformedTargetRegressor

# Dönüştürülmüş sütun adı öneki -> kullanıcıya gösterilen grup adı
GRUP_KURALLARI: list[tuple[str, str]] = [
    ("kat__il_", "Konum"),
    ("say__log_ilce_ref_m2", "Konum"),
    ("say__log_brut_m2", "Büyüklük"),
    ("say__oda_no", "Oda sayısı"),
    ("kat__yas_grubu_", "Bina yaşı"),
    ("say__bulundugu_kat", "Kat"),
    ("say__toplam_kat", "Kat"),
    ("say__kat_", "Kat"),
    ("kat__ev_tipi_", "Ev tipi"),
    ("kat__isitma_", "Isıtma"),
    ("say__asansor", "Asansör"),
    ("say__otopark", "Otopark"),
    ("say__esyali", "Eşya"),
    ("say__site_icerisinde", "Site"),
    ("say__balkon", "Balkon"),
]
GRUPLAR = list(dict.fromkeys(g for _, g in GRUP_KURALLARI))
MIN_ILCE_ORNEK = 20


def grup_adi(sutun: str) -> str:
    for onek, grup in GRUP_KURALLARI:
        if sutun.startswith(onek):
            return grup
    raise KeyError(f"Gruplanamayan sütun: {sutun}")


def deger_metni(grup: str, ilan: pd.Series) -> str:
    """Bir özellik grubunun ilandaki değerini okunur metne çevirir."""
    var_yok = lambda s, var, yok: var if bool(ilan[s]) else yok  # noqa: E731
    if grup == "Konum":
        return f"{ilan['ilce']}, {ilan['il']}"
    if grup == "Büyüklük":
        return f"{int(ilan['brut_m2'])} m²"
    if grup == "Oda sayısı":
        return str(ilan["oda_sayisi"])
    if grup == "Bina yaşı":
        return "Sıfır bina" if int(ilan["bina_yasi"]) == 0 else f"{int(ilan['bina_yasi'])} yıllık"
    if grup == "Kat":
        kat, toplam = int(ilan["bulundugu_kat"]), int(ilan["toplam_kat"])
        ad = "Bodrum kat" if kat < 0 else "Zemin kat" if kat == 0 else f"{kat}. kat"
        return f"{ad} ({toplam} katlı bina)"
    if grup == "Ev tipi":
        return str(ilan["ev_tipi"])
    if grup == "Isıtma":
        return str(ilan["isitma"])
    if grup == "Asansör":
        return var_yok("asansor", "Asansörlü", "Asansörsüz")
    if grup == "Otopark":
        return var_yok("otopark", "Otoparklı", "Otoparksız")
    if grup == "Eşya":
        return var_yok("esyali", "Eşyalı", "Eşyasız")
    if grup == "Site":
        return var_yok("site_icerisinde", "Site içinde", "Site dışında")
    if grup == "Balkon":
        return var_yok("balkon", "Balkonlu", "Balkonsuz")
    raise KeyError(grup)


@dataclass
class Katki:
    grup: str
    deger: str
    log_katki: float   # φ (log uzayında)
    carpan: float      # exp(φ): 1.15 = +%15
    tl: float          # TL karşılığı (sıralı çarpımla)

    @property
    def yuzde(self) -> float:
        return (self.carpan - 1) * 100


@dataclass
class Aciklama:
    baz_tl: float
    baz_etiketi: str       # ör. "Merkez, Çanakkale'deki ortalama ilan"
    tahmin_tl: float
    katkilar: list[Katki]  # |etki| büyükten küçüğe


class Aciklayici:
    """Log-doğrusal model için kesin SHAP açıklaması.

    model      : eğitilmiş TransformedTargetRegressor(Pipeline([("on", ColumnTransformer), ("model", doğrusal)]))
    arka_plan  : "ortalama ilan"ı tanımlayan veri (genellikle eğitim verisi, ozellik_hazirla'dan geçmiş)
    """

    def __init__(self, model: TransformedTargetRegressor, arka_plan: pd.DataFrame):
        boru = model.regressor_
        self.on_isleme = boru.named_steps["on"]
        dogrusal = boru.named_steps["model"]
        self.katsayilar = np.asarray(dogrusal.coef_, dtype=float)
        self.sabit = float(dogrusal.intercept_)
        self.sutunlar = list(self.on_isleme.get_feature_names_out())
        self.gruplar = np.array([grup_adi(s) for s in self.sutunlar])
        X = self._donustur(arka_plan)
        self.ortalama = X.mean(axis=0)
        self.baz_log = self.sabit + float(self.katsayilar @ self.ortalama)
        self.konum_maskesi = self.gruplar == "Konum"
        anahtar = list(zip(arka_plan["il"], arka_plan["ilce"]))
        gruplu = pd.DataFrame(X).groupby(pd.Series(anahtar, index=range(len(anahtar))).values)
        self.ilce_ortalamalari = {k: g.mean().to_numpy() for k, g in gruplu if len(g) >= MIN_ILCE_ORNEK}

    def _donustur(self, df: pd.DataFrame) -> np.ndarray:
        X = self.on_isleme.transform(df)
        return X.toarray() if hasattr(X, "toarray") else np.asarray(X, dtype=float)

    def shap_degerleri(self, df: pd.DataFrame) -> pd.DataFrame:
        """Her ilan × her özellik grubu için log uzayındaki SHAP değerleri."""
        phi = (self._donustur(df) - self.ortalama) * self.katsayilar
        sutun_bazinda = pd.DataFrame(phi, columns=self.sutunlar, index=df.index)
        return sutun_bazinda.T.groupby(self.gruplar).sum().T[GRUPLAR]

    def baz_vektoru(self, ilan: pd.DataFrame, baz: str = "ilce") -> tuple[np.ndarray, str]:
        """Başlangıç noktasının dönüştürülmüş özellik vektörü ve kullanıcıya gösterilecek adı."""
        satir = ilan.iloc[0]
        if baz == "genel":
            return self.ortalama, "Tüm ilanların ortalaması"
        if baz != "ilce":
            raise ValueError("baz 'ilce' ya da 'genel' olmalı")
        konum = f"{satir['ilce']}, {satir['il']}"
        anahtar = (satir["il"], satir["ilce"])
        if anahtar in self.ilce_ortalamalari:
            return self.ilce_ortalamalari[anahtar], f"{konum} ortalama ilan"
        # Yedek: genel ortalama özellikler, ama konum bu ilanınki
        m = self.ortalama.copy()
        m[self.konum_maskesi] = self._donustur(ilan)[0][self.konum_maskesi]
        return m, f"{konum}, ortalama özellikli ev"

    def acikla(self, ilan: pd.DataFrame | pd.Series, baz: str = "ilce") -> Aciklama:
        if isinstance(ilan, pd.Series):
            ilan = ilan.to_frame().T.infer_objects()
        if len(ilan) != 1:
            raise ValueError("acikla() tek ilan bekler")
        m, etiket = self.baz_vektoru(ilan, baz)
        phi_sutun = (self._donustur(ilan)[0] - m) * self.katsayilar
        phi = pd.Series(phi_sutun).groupby(self.gruplar).sum()[GRUPLAR]
        if baz == "ilce":
            phi = phi.drop("Konum")  # ilçe içinde konum sabit: katkısı 0
        satir = ilan.iloc[0]
        baz_tl = float(np.exp(self.sabit + float(self.katsayilar @ m)))
        katkilar, mevcut = [], baz_tl
        for grup in phi.abs().sort_values(ascending=False).index:
            yeni = mevcut * float(np.exp(phi[grup]))
            katkilar.append(Katki(grup, deger_metni(grup, satir), float(phi[grup]),
                                  float(np.exp(phi[grup])), yeni - mevcut))
            mevcut = yeni
        return Aciklama(baz_tl=baz_tl, baz_etiketi=etiket, tahmin_tl=mevcut, katkilar=katkilar)
