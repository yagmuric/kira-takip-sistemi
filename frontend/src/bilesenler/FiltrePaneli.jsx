import { useEffect, useId, useState } from "react";
import { UYARI_STILI } from "./UyariRozeti.jsx";
import {
  EVET_HAYIR_FILTRELERI,
  KAYNAK_ADLARI,
  aktifFiltreSayisi,
  cokluDegistir,
  filtreleriTemizle,
  tekAyarla,
} from "../filtreler.js";

function Bolum({ baslik, children }) {
  return (
    <fieldset className="border-b border-cizgi py-4 last:border-b-0">
      <legend className="mb-2 text-sm font-semibold">{baslik}</legend>
      {children}
    </fieldset>
  );
}

function Cip({ secili, onClick, children }) {
  return (
    <button
      type="button"
      aria-pressed={secili}
      onClick={onClick}
      className={`rounded-full border px-3 py-1 text-sm transition ${
        secili ? "border-marka bg-marka-acik font-medium text-marka" : "border-cizgi bg-yuzey hover:border-marka/40"
      }`}
    >
      {children}
    </button>
  );
}

/** Sayı alanı: her tuşta değil, alandan çıkınca ya da Enter'a basınca uygular. */
function SayiGirdisi({ etiket, deger, uygula, yerTutucu }) {
  const id = useId();
  const [yerel, setYerel] = useState(deger ?? "");
  useEffect(() => setYerel(deger ?? ""), [deger]);
  const gonder = () => {
    const temiz = String(yerel).replace(/\D/g, "");
    if (temiz !== String(deger ?? "")) uygula(temiz);
  };
  return (
    <div className="min-w-0 flex-1">
      <label htmlFor={id} className="mb-1 block text-xs text-metin-ikincil">
        {etiket}
      </label>
      <input
        id={id}
        inputMode="numeric"
        value={yerel}
        placeholder={yerTutucu}
        onChange={(e) => setYerel(e.target.value)}
        onBlur={gonder}
        onKeyDown={(e) => e.key === "Enter" && gonder()}
        className="w-full rounded-lg border border-cizgi bg-yuzey px-3 py-2 text-sm tabular"
      />
    </div>
  );
}

function IlceListesi({ ilceler, secili, degistir }) {
  const [arama, setArama] = useState("");
  const gorunen = ilceler.filter((i) => i.ad.toLocaleLowerCase("tr-TR").includes(arama.toLocaleLowerCase("tr-TR")));
  return (
    <div>
      {ilceler.length > 12 && (
        <input
          type="search"
          value={arama}
          onChange={(e) => setArama(e.target.value)}
          placeholder="İlçe ara…"
          aria-label="İlçe ara"
          className="mb-2 w-full rounded-lg border border-cizgi bg-yuzey px-3 py-2 text-sm"
        />
      )}
      <ul className="max-h-56 space-y-0.5 overflow-y-auto pr-1">
        {gorunen.map((i) => (
          <li key={i.ad}>
            <label className="flex cursor-pointer items-center gap-2 rounded px-1 py-1 text-sm hover:bg-zemin">
              <input
                type="checkbox"
                checked={secili.includes(i.ad)}
                onChange={() => degistir(i.ad)}
                className="h-4 w-4 accent-marka"
              />
              <span className="flex-1">{i.ad}</span>
              <span className="text-xs text-metin-ikincil tabular">{i.ilan_sayisi}</span>
            </label>
          </li>
        ))}
        {gorunen.length === 0 && <li className="px-1 text-sm text-metin-ikincil">Eşleşen ilçe yok</li>}
      </ul>
    </div>
  );
}

export default function FiltrePaneli({ params, setParams, secenekler }) {
  const il = params.get("il") || "";
  const ayarla = (k, v) => setParams(tekAyarla(params, k, v));
  const coklu = (k, v) => setParams(cokluDegistir(params, k, v));
  const secili = (k, v) => params.getAll(k).includes(v);
  const esikler = secenekler.uyari_esikleri;
  const uyariAciklamasi = {
    uygun: `fark ≤ %${esikler.sari}`,
    biraz_yuksek: `%${esikler.sari}–${esikler.kirmizi}`,
    yuksek: `> %${esikler.kirmizi}`,
  };

  return (
    <div>
      <div className="flex items-center justify-between pb-2">
        <h2 className="text-base font-semibold">Filtreler</h2>
        {aktifFiltreSayisi(params) > 0 && (
          <button type="button" onClick={() => setParams(filtreleriTemizle(params))} className="text-sm text-marka hover:underline">
            Temizle
          </button>
        )}
      </div>

      <Bolum baslik="İlan kaynağı">
        <div className="flex flex-wrap gap-1.5">
          {Object.entries(KAYNAK_ADLARI).map(([kod, ad]) => (
            <Cip key={kod} secili={secili("kaynak", kod)} onClick={() => coklu("kaynak", kod)}>
              {ad} <span className="text-xs text-metin-ikincil tabular">({(secenekler.kaynak_sayilari?.[kod] ?? 0).toLocaleString("tr-TR")})</span>
            </Cip>
          ))}
        </div>
      </Bolum>

      <Bolum baslik="Konum">
        <label className="sr-only" htmlFor="il-sec">
          İl
        </label>
        <select
          id="il-sec"
          value={il}
          onChange={(e) => ayarla("il", e.target.value)}
          className="w-full rounded-lg border border-cizgi bg-yuzey px-3 py-2 text-sm"
        >
          <option value="">Tüm iller</option>
          {Object.keys(secenekler.iller).map((i) => (
            <option key={i} value={i}>
              {i}
            </option>
          ))}
        </select>
        {il && (
          <div className="mt-3">
            <IlceListesi ilceler={secenekler.iller[il]} secili={params.getAll("ilce")} degistir={(v) => coklu("ilce", v)} />
          </div>
        )}
      </Bolum>

      <Bolum baslik="Fiyat değerlendirmesi">
        <div className="flex flex-col gap-1.5">
          {Object.entries(secenekler.uyari_siniflari).map(([kod, ad]) => (
            <label key={kod} className="flex cursor-pointer items-center gap-2 text-sm">
              <input type="checkbox" checked={secili("uyari", kod)} onChange={() => coklu("uyari", kod)} className="h-4 w-4 accent-marka" />
              <span className={`inline-flex h-5 w-5 items-center justify-center rounded-full text-xs font-bold ${UYARI_STILI[kod].sinif}`} aria-hidden="true">
                {UYARI_STILI[kod].simge}
              </span>
              {ad}
              <span className="text-xs text-metin-ikincil">({uyariAciklamasi[kod]})</span>
            </label>
          ))}
        </div>
      </Bolum>

      <Bolum baslik="Aylık kira (TL)">
        <div className="flex gap-2">
          <SayiGirdisi etiket="En az" deger={params.get("min_kira")} uygula={(v) => ayarla("min_kira", v)} yerTutucu="0" />
          <SayiGirdisi etiket="En çok" deger={params.get("max_kira")} uygula={(v) => ayarla("max_kira", v)} yerTutucu="Sınırsız" />
        </div>
      </Bolum>

      <Bolum baslik="Oda sayısı">
        <div className="flex flex-wrap gap-1.5">
          {secenekler.oda_sayilari.map((o) => (
            <Cip key={o} secili={secili("oda_sayisi", o)} onClick={() => coklu("oda_sayisi", o)}>
              {o}
            </Cip>
          ))}
        </div>
      </Bolum>

      <Bolum baslik="Ev tipi">
        <div className="flex flex-wrap gap-1.5">
          {secenekler.ev_tipleri.map((t) => (
            <Cip key={t} secili={secili("ev_tipi", t)} onClick={() => coklu("ev_tipi", t)}>
              {t}
            </Cip>
          ))}
        </div>
      </Bolum>

      <Bolum baslik="Brüt alan (m²)">
        <div className="flex gap-2">
          <SayiGirdisi etiket="En az" deger={params.get("min_m2")} uygula={(v) => ayarla("min_m2", v)} yerTutucu="0" />
          <SayiGirdisi etiket="En çok" deger={params.get("max_m2")} uygula={(v) => ayarla("max_m2", v)} yerTutucu="Sınırsız" />
        </div>
      </Bolum>

      <Bolum baslik="Bina yaşı">
        <label className="sr-only" htmlFor="yas-sec">
          En fazla bina yaşı
        </label>
        <select
          id="yas-sec"
          value={params.get("max_bina_yasi") || ""}
          onChange={(e) => ayarla("max_bina_yasi", e.target.value)}
          className="w-full rounded-lg border border-cizgi bg-yuzey px-3 py-2 text-sm"
        >
          <option value="">Farketmez</option>
          <option value="5">En fazla 5 yıllık</option>
          <option value="10">En fazla 10 yıllık</option>
          <option value="20">En fazla 20 yıllık</option>
          <option value="30">En fazla 30 yıllık</option>
        </select>
      </Bolum>

      <Bolum baslik="Özellikler">
        <div className="space-y-2">
          {EVET_HAYIR_FILTRELERI.map(({ anahtar, ad }) => {
            const deger = params.get(anahtar) || "";
            return (
              <div key={anahtar} className="flex items-center justify-between gap-2">
                <span className="text-sm">{ad}</span>
                <div className="inline-flex rounded-lg border border-cizgi p-0.5" role="group" aria-label={ad}>
                  {[
                    ["", "Farketmez"],
                    ["true", "Var"],
                    ["false", "Yok"],
                  ].map(([d, etiket]) => (
                    <button
                      key={d}
                      type="button"
                      aria-pressed={deger === d}
                      onClick={() => ayarla(anahtar, d)}
                      className={`rounded-md px-2 py-0.5 text-xs ${deger === d ? "bg-marka text-white" : "text-metin-ikincil hover:bg-zemin"}`}
                    >
                      {etiket}
                    </button>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      </Bolum>

      <Bolum baslik="Isıtma">
        <div className="flex flex-wrap gap-1.5">
          {secenekler.isitma_tipleri.map((t) => (
            <Cip key={t} secili={secili("isitma", t)} onClick={() => coklu("isitma", t)}>
              {t}
            </Cip>
          ))}
        </div>
      </Bolum>
    </div>
  );
}
