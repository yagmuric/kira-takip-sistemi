import UyariRozeti, { UYARI_STILI } from "./UyariRozeti.jsx";
import { tl } from "../bicim.js";

// İlan fiyatı – tahmini adil kira karşılaştırması ve uyarı kutusu.
export default function FiyatOzeti({ kira, tahmin, alt, ust, hataPayi, uyari }) {
  const stil = uyari ? UYARI_STILI[uyari.kod] : null;
  return (
    <section className="rounded-xl border border-cizgi bg-yuzey p-4 sm:p-6" aria-label="Fiyat değerlendirmesi">
      <dl className={`grid gap-4 ${kira ? "sm:grid-cols-2" : ""}`}>
        {kira ? (
          <div>
            <dt className="text-sm text-metin-ikincil">İlan fiyatı</dt>
            <dd className="text-3xl font-bold tabular">
              {tl(kira)}
              <span className="text-base font-normal text-metin-ikincil"> /ay</span>
            </dd>
          </div>
        ) : null}
        <div>
          <dt className="text-sm text-metin-ikincil">Tahmini adil kira</dt>
          <dd className="text-3xl font-bold tabular text-marka">{tl(tahmin)}</dd>
          <dd className="mt-1 text-xs text-metin-ikincil tabular">
            Olası aralık {tl(alt)} – {tl(ust)} <span className="whitespace-nowrap">(modelin hata payı ±%{hataPayi.toLocaleString("tr-TR")})</span>
          </dd>
        </div>
      </dl>
      {uyari && (
        <div className={`mt-4 flex flex-wrap items-center gap-3 rounded-lg border p-3 ${stil.sinif} ${stil.kenar}`} role="status">
          <UyariRozeti uyari={uyari} buyuk />
          <p className="text-sm">{uyari.mesaj}</p>
        </div>
      )}
    </section>
  );
}
