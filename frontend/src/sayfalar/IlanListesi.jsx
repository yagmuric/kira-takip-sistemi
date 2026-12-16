import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api } from "../api.js";
import { useApi } from "../kancalar.js";
import FiltrePaneli from "../bilesenler/FiltrePaneli.jsx";
import IlanKarti from "../bilesenler/IlanKarti.jsx";
import { HataKutusu, KartIskeleti, Yukleniyor } from "../bilesenler/Durumlar.jsx";
import { SIRALAMA_ADLARI, aktifFiltreSayisi, filtreleriTemizle, sayfaAyarla, tekAyarla } from "../filtreler.js";

function Sayfalama({ sayfa, sayfaSayisi, git }) {
  if (sayfaSayisi <= 1) return null;
  const dugme = "rounded-lg border border-cizgi bg-yuzey px-3 py-2 text-sm disabled:opacity-40 enabled:hover:border-marka/40";
  return (
    <nav className="mt-6 flex items-center justify-center gap-3" aria-label="Sayfalar">
      <button type="button" className={dugme} disabled={sayfa <= 1} onClick={() => git(sayfa - 1)}>
        ← Önceki
      </button>
      <span className="text-sm text-metin-ikincil tabular">
        Sayfa {sayfa} / {sayfaSayisi}
      </span>
      <button type="button" className={dugme} disabled={sayfa >= sayfaSayisi} onClick={() => git(sayfa + 1)}>
        Sonraki →
      </button>
    </nav>
  );
}

/** Listedeki ilanların çoğunun sentetik olduğunu açıkça söyler; gerçek ilanlara tek tıkla geçirir. */
function VeriNotu({ params, setParams, gercekSayisi }) {
  const secili = params.getAll("kaynak");
  const yalnizGercek = secili.length === 1 && secili[0] === "gercek";
  const gercegeGec = () => {
    const yeni = new URLSearchParams(params);
    yeni.delete("kaynak");
    yeni.delete("sayfa");
    yeni.append("kaynak", "gercek");
    setParams(yeni);
  };
  return (
    <div className="mb-4 rounded-xl border border-marka/20 bg-marka-acik px-4 py-3 text-sm" role="note">
      {yalnizGercek ? (
        <p>
          <strong>Gerçek ilanlar:</strong> Çanakkale'den elle derlenen {gercekSayisi} ilan. Model bu ilanları eğitimde
          görmedi; buradaki tahminler modelin gerçek piyasadaki sınavıdır.
        </p>
      ) : (
        <p>
          Listedeki ilanların çoğu, modeli geliştirmek için üretilmiş <strong>örnek (sentetik)</strong> ilanlardır.
          {gercekSayisi > 0 && (
            <>
              {" "}
              <button type="button" onClick={gercegeGec} className="font-semibold text-marka hover:underline">
                Çanakkale'den derlenen {gercekSayisi} gerçek ilanı göster →
              </button>
            </>
          )}
        </p>
      )}
    </div>
  );
}

export default function IlanListesi() {
  const [params, setParams] = useSearchParams();
  const [cekmeceAcik, setCekmeceAcik] = useState(false);
  const secenekler = useApi(api.secenekler, "sabit");
  const sorgu = params.toString();
  const ilanlar = useApi(() => api.ilanlar(params), sorgu);
  const filtreSayisi = aktifFiltreSayisi(params);
  const sayfa = Number(params.get("sayfa") || 1);

  // Çekmece açıkken arka plan kaymasın; Esc ile kapansın
  useEffect(() => {
    if (!cekmeceAcik) return;
    const kapat = (e) => e.key === "Escape" && setCekmeceAcik(false);
    document.body.style.overflow = "hidden";
    window.addEventListener("keydown", kapat);
    return () => {
      document.body.style.overflow = "";
      window.removeEventListener("keydown", kapat);
    };
  }, [cekmeceAcik]);

  const sayfayaGit = (s) => {
    setParams(sayfaAyarla(params, s));
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  if (secenekler.hata) return <HataKutusu hata={secenekler.hata} yenidenDene={secenekler.yenile} />;
  if (!secenekler.veri) return <Yukleniyor metin="Seçenekler yükleniyor…" />;

  const panel = <FiltrePaneli params={params} setParams={setParams} secenekler={secenekler.veri} />;

  return (
    <div className="lg:grid lg:grid-cols-[17rem_1fr] lg:gap-8">
      {/* Masaüstü: yan panel */}
      <aside className="hidden lg:block">
        <div className="sticky top-20 max-h-[calc(100vh-6rem)] overflow-y-auto rounded-xl border border-cizgi bg-yuzey px-4 py-3">
          {panel}
        </div>
      </aside>

      {/* Telefon: alttan açılan çekmece */}
      {cekmeceAcik && (
        <div className="fixed inset-0 z-40 lg:hidden" role="dialog" aria-modal="true" aria-label="Filtreler">
          <div className="absolute inset-0 bg-black/40" onClick={() => setCekmeceAcik(false)} />
          <div className="absolute inset-x-0 bottom-0 flex max-h-[88vh] flex-col rounded-t-2xl bg-yuzey">
            <div className="overflow-y-auto px-4 pt-4">{panel}</div>
            <div className="border-t border-cizgi p-3">
              <button
                type="button"
                onClick={() => setCekmeceAcik(false)}
                className="w-full rounded-lg bg-marka py-3 font-semibold text-white"
              >
                {ilanlar.veri ? `${ilanlar.veri.toplam.toLocaleString("tr-TR")} ilanı göster` : "Uygula"}
              </button>
            </div>
          </div>
        </div>
      )}

      <section aria-labelledby="sonuc-baslik">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 id="sonuc-baslik" className="text-xl font-bold">
              Kiralık ilanlar
            </h1>
            <p className="text-sm text-metin-ikincil" aria-live="polite">
              {ilanlar.veri ? `${ilanlar.veri.toplam.toLocaleString("tr-TR")} ilan bulundu` : "Aranıyor…"}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setCekmeceAcik(true)}
              className="rounded-lg border border-cizgi bg-yuzey px-3 py-2 text-sm font-medium lg:hidden"
            >
              Filtreler{filtreSayisi > 0 && <span className="ml-1 rounded-full bg-marka px-1.5 text-xs text-white">{filtreSayisi}</span>}
            </button>
            <label htmlFor="siralama" className="sr-only">
              Sıralama
            </label>
            <select
              id="siralama"
              value={params.get("siralama") || "varsayilan"}
              onChange={(e) => setParams(tekAyarla(params, "siralama", e.target.value === "varsayilan" ? "" : e.target.value))}
              className="rounded-lg border border-cizgi bg-yuzey px-3 py-2 text-sm"
            >
              {secenekler.veri.siralamalar.map((s) => (
                <option key={s} value={s}>
                  {SIRALAMA_ADLARI[s] || s}
                </option>
              ))}
            </select>
          </div>
        </div>

        <VeriNotu params={params} setParams={setParams} gercekSayisi={secenekler.veri.kaynak_sayilari?.gercek ?? 0} />

        {ilanlar.hata && <HataKutusu hata={ilanlar.hata} yenidenDene={ilanlar.yenile} />}

        {!ilanlar.veri && ilanlar.yukleniyor && (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {Array.from({ length: 6 }, (_, i) => (
              <KartIskeleti key={i} />
            ))}
          </div>
        )}

        {ilanlar.veri && ilanlar.veri.toplam === 0 && (
          <div className="rounded-xl border border-dashed border-cizgi bg-yuzey p-10 text-center">
            <p className="font-medium">Bu filtrelere uyan ilan yok.</p>
            <button type="button" onClick={() => setParams(filtreleriTemizle(params))} className="mt-2 text-sm text-marka hover:underline">
              Filtreleri temizle
            </button>
          </div>
        )}

        {ilanlar.veri && ilanlar.veri.toplam > 0 && (
          <>
            <ul className={`grid gap-4 sm:grid-cols-2 xl:grid-cols-3 ${ilanlar.yukleniyor ? "opacity-60" : ""}`}>
              {ilanlar.veri.ilanlar.map((ilan) => (
                <li key={ilan.ilan_id} className="flex">
                  <IlanKarti ilan={ilan} />
                </li>
              ))}
            </ul>
            <Sayfalama sayfa={sayfa} sayfaSayisi={ilanlar.veri.sayfa_sayisi} git={sayfayaGit} />
          </>
        )}
      </section>
    </div>
  );
}
