"""SQLite veritabanı: ilan tablosu, ilk yükleme ve filtreli sorgular.

İki kaynak birlikte yüklenir: sentetik ilanlar ve elle derlenen gerçek ilanlar (kaynak sütunu).
Gerçek ilanların sitedeki ilan numarası gösterilmez; onlara yeni numara verilir.

Her ilanın tahmini adil kirası, fiyat farkı ve uyarı sınıfı yükleme sırasında hesaplanıp
saklanır. Böylece "yalnızca 🔴 ilanlar" ya da "en avantajlı ilanlar" gibi filtre ve
sıralamalar doğrudan SQL ile yapılır. Model değişirse (sürüm farklıysa) tahminler yenilenir.
"""
from __future__ import annotations

import hashlib
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from ml import config
from backend.servis import TahminServisi

BOOL_SUTUNLAR = ["asansor", "otopark", "esyali", "site_icerisinde", "balkon"]
ILAN_SUTUNLARI = config.TUM_SUTUNLAR + ["kaynak", "tahmini_adil_kira", "fark_yuzde", "uyari"]
KAYNAKLAR = ["gercek", "sentetik"]
GERCEK_ILAN_NO_BASLANGICI = 900_001  # gerçek ilanlara verilen site içi numaralar buradan başlar

SEMA = """
CREATE TABLE IF NOT EXISTS ilanlar (
    ilan_id           INTEGER PRIMARY KEY,
    il                TEXT    NOT NULL,
    ilce              TEXT    NOT NULL,
    ev_tipi           TEXT    NOT NULL,
    oda_sayisi        TEXT    NOT NULL,
    brut_m2           INTEGER NOT NULL,
    bina_yasi         INTEGER NOT NULL,
    bulundugu_kat     INTEGER NOT NULL,
    toplam_kat        INTEGER NOT NULL,
    asansor           INTEGER NOT NULL,
    otopark           INTEGER NOT NULL,
    esyali            INTEGER NOT NULL,
    site_icerisinde   INTEGER NOT NULL,
    balkon            INTEGER NOT NULL,
    isitma            TEXT    NOT NULL,
    kira              INTEGER NOT NULL,
    kaynak            TEXT    NOT NULL,
    tahmini_adil_kira REAL    NOT NULL,
    fark_yuzde        REAL    NOT NULL,
    uyari             INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_ilan_konum ON ilanlar (il, ilce);
CREATE INDEX IF NOT EXISTS ix_ilan_uyari ON ilanlar (uyari);
CREATE INDEX IF NOT EXISTS ix_ilan_kira  ON ilanlar (kira);
CREATE INDEX IF NOT EXISTS ix_ilan_kaynak ON ilanlar (kaynak);
CREATE TABLE IF NOT EXISTS meta (anahtar TEXT PRIMARY KEY, deger TEXT);
"""

SIRALAMALAR = {
    "varsayilan": "kaynak ASC, ilan_id ASC",          # önce gerçek ilanlar
    "fiyat_artan": "kira ASC, ilan_id ASC",
    "fiyat_azalan": "kira DESC, ilan_id ASC",
    "firsat": "fark_yuzde ASC, ilan_id ASC",        # adil kiraya göre en avantajlı
    "pahali": "fark_yuzde DESC, ilan_id ASC",       # adil kiraya göre en pahalı
    "m2_azalan": "brut_m2 DESC, ilan_id ASC",
    "yeni_bina": "bina_yasi ASC, ilan_id ASC",
}


def baglan(yol: Path) -> sqlite3.Connection:
    yol.parent.mkdir(parents=True, exist_ok=True)
    baglanti = sqlite3.connect(yol, check_same_thread=False)
    baglanti.row_factory = sqlite3.Row
    return baglanti


def _meta(baglanti: sqlite3.Connection, anahtar: str) -> str | None:
    satir = baglanti.execute("SELECT deger FROM meta WHERE anahtar = ?", (anahtar,)).fetchone()
    return satir["deger"] if satir else None


def _veri_imzasi(*dosyalar: Path | None) -> str:
    h = hashlib.sha1()
    for d in dosyalar:
        if d is not None and d.exists():
            h.update(d.read_bytes())
    return h.hexdigest()[:16]


def gercek_ilanlari_oku(yol: Path) -> pd.DataFrame:
    """Gerçek ilanları okur; sitenin ilan numarasını kaynak sitedekinden bağımsız verir."""
    gercek = pd.read_csv(yol, encoding="utf-8-sig")[config.TUM_SUTUNLAR].reset_index(drop=True)
    gercek["ilan_id"] = range(GERCEK_ILAN_NO_BASLANGICI, GERCEK_ILAN_NO_BASLANGICI + len(gercek))
    return gercek


def hazirla(baglanti: sqlite3.Connection, kaynak_veri: Path, servis: TahminServisi,
            gercek_veri: Path | None = None) -> str:
    """Tabloyu kaynak CSV'lerden kurar; model ya da veri değişmediyse dokunmaz.

    Dönen değer yapılan işlemi anlatır: "yuklendi" (boş tablo dolduruldu), "yenilendi" (model ya da
    kaynak veri değiştiği için yeniden kuruldu), "hazir" (değişiklik yok).
    """
    if gercek_veri is not None and not gercek_veri.exists():
        gercek_veri = None
    sutunlar = {r["name"] for r in baglanti.execute("PRAGMA table_info(ilanlar)")}
    if sutunlar and "kaynak" not in sutunlar:  # eski şema
        baglanti.execute("DROP TABLE ilanlar")
    baglanti.executescript(SEMA)
    imza = _veri_imzasi(kaynak_veri, gercek_veri)
    sayi = baglanti.execute("SELECT COUNT(*) FROM ilanlar").fetchone()[0]
    if sayi > 0 and _meta(baglanti, "model_surumu") == servis.surum and _meta(baglanti, "veri_imzasi") == imza:
        return "hazir"

    ham = pd.read_csv(kaynak_veri, encoding="utf-8-sig")[config.TUM_SUTUNLAR]  # gerçek adil kira vb. alınmaz
    ham["kaynak"] = "sentetik"
    if gercek_veri is not None:
        gercek = gercek_ilanlari_oku(gercek_veri)
        if gercek["ilan_id"].min() <= ham["ilan_id"].max():
            raise ValueError("Sentetik ilan numaraları gerçek ilanlara ayrılan aralığa taşıyor.")
        gercek["kaynak"] = "gercek"
        ham = pd.concat([ham, gercek], ignore_index=True)

    for s in BOOL_SUTUNLAR:
        ham[s] = ham[s].astype(bool)
    tablo = pd.concat([ham, servis.degerlendir(ham[config.TUM_SUTUNLAR])], axis=1)
    for s in BOOL_SUTUNLAR:
        tablo[s] = tablo[s].astype(int)

    with baglanti:
        baglanti.execute("DELETE FROM ilanlar")
        yer = ", ".join("?" * len(ILAN_SUTUNLARI))
        baglanti.executemany(f"INSERT INTO ilanlar ({', '.join(ILAN_SUTUNLARI)}) VALUES ({yer})",
                             tablo[ILAN_SUTUNLARI].itertuples(index=False, name=None))
        baglanti.execute("INSERT OR REPLACE INTO meta VALUES ('model_surumu', ?)", (servis.surum,))
        baglanti.execute("INSERT OR REPLACE INTO meta VALUES ('veri_imzasi', ?)", (imza,))
    return "yuklendi" if sayi == 0 else "yenilendi"


# --- Sorgular -------------------------------------------------------------------
@dataclass
class IlanFiltresi:
    il: str | None = None
    ilce: list[str] = field(default_factory=list)
    ev_tipi: list[str] = field(default_factory=list)
    oda_sayisi: list[str] = field(default_factory=list)
    isitma: list[str] = field(default_factory=list)
    uyari: list[int] = field(default_factory=list)
    kaynak: list[str] = field(default_factory=list)
    min_kira: int | None = None
    max_kira: int | None = None
    min_m2: int | None = None
    max_m2: int | None = None
    max_bina_yasi: int | None = None
    asansor: bool | None = None
    otopark: bool | None = None
    esyali: bool | None = None
    site_icerisinde: bool | None = None
    balkon: bool | None = None
    siralama: str = "varsayilan"
    sayfa: int = 1
    sayfa_boyutu: int = 20

    def sql(self) -> tuple[str, list]:
        kosullar, degerler = [], []

        def ekle(kosul: str, *d):
            kosullar.append(kosul)
            degerler.extend(d)

        def liste(sutun: str, secenekler: list):
            if secenekler:
                ekle(f"{sutun} IN ({', '.join('?' * len(secenekler))})", *secenekler)

        if self.il:
            ekle("il = ?", self.il)
        liste("ilce", self.ilce)
        liste("ev_tipi", self.ev_tipi)
        liste("oda_sayisi", self.oda_sayisi)
        liste("isitma", self.isitma)
        liste("uyari", self.uyari)
        liste("kaynak", self.kaynak)
        for sutun, deger, op in [("kira", self.min_kira, ">="), ("kira", self.max_kira, "<="),
                                 ("brut_m2", self.min_m2, ">="), ("brut_m2", self.max_m2, "<="),
                                 ("bina_yasi", self.max_bina_yasi, "<=")]:
            if deger is not None:
                ekle(f"{sutun} {op} ?", deger)
        for s in BOOL_SUTUNLAR:
            deger = getattr(self, s)
            if deger is not None:
                ekle(f"{s} = ?", int(deger))
        return (" WHERE " + " AND ".join(kosullar)) if kosullar else "", degerler


def ilanlari_getir(baglanti: sqlite3.Connection, f: IlanFiltresi) -> tuple[int, list[sqlite3.Row]]:
    nerede, degerler = f.sql()
    toplam = baglanti.execute(f"SELECT COUNT(*) FROM ilanlar{nerede}", degerler).fetchone()[0]
    sira = SIRALAMALAR[f.siralama]  # yalnızca beyaz listedeki ifadeler SQL'e girer
    satirlar = baglanti.execute(
        f"SELECT * FROM ilanlar{nerede} ORDER BY {sira} LIMIT ? OFFSET ?",
        [*degerler, f.sayfa_boyutu, (f.sayfa - 1) * f.sayfa_boyutu],
    ).fetchall()
    return toplam, satirlar


def ilan_getir(baglanti: sqlite3.Connection, ilan_id: int) -> sqlite3.Row | None:
    return baglanti.execute("SELECT * FROM ilanlar WHERE ilan_id = ?", (ilan_id,)).fetchone()


def ozet_bilgiler(baglanti: sqlite3.Connection) -> dict:
    satir = baglanti.execute(
        "SELECT COUNT(*) n, MIN(kira) min_kira, MAX(kira) max_kira, MIN(brut_m2) min_m2, MAX(brut_m2) max_m2, "
        "MAX(bina_yasi) max_yas FROM ilanlar").fetchone()
    ilce_sayilari = {(r["il"], r["ilce"]): r["n"] for r in
                     baglanti.execute("SELECT il, ilce, COUNT(*) n FROM ilanlar GROUP BY il, ilce")}
    uyari_sayilari = {r["uyari"]: r["n"] for r in
                      baglanti.execute("SELECT uyari, COUNT(*) n FROM ilanlar GROUP BY uyari")}
    kaynak_sayilari = {r["kaynak"]: r["n"] for r in
                       baglanti.execute("SELECT kaynak, COUNT(*) n FROM ilanlar GROUP BY kaynak")}
    return {"satir": dict(satir), "ilce_sayilari": ilce_sayilari, "uyari_sayilari": uyari_sayilari,
            "kaynak_sayilari": kaynak_sayilari}


def tum_ilanlar(baglanti: sqlite3.Connection) -> pd.DataFrame:
    df = pd.read_sql_query(f"SELECT {', '.join(config.TUM_SUTUNLAR)} FROM ilanlar", baglanti)
    for s in BOOL_SUTUNLAR:
        df[s] = df[s].astype(bool)
    return df
