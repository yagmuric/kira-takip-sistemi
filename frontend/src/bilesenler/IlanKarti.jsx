import { Link } from "react-router-dom";
import UyariRozeti from "./UyariRozeti.jsx";
import KaynakRozeti from "./KaynakRozeti.jsx";
import { binaYasiMetni, katMetni, tl } from "../bicim.js";

const OZELLIK_ETIKETLERI = [
  ["esyali", "Eşyalı"],
  ["asansor", "Asansör"],
  ["site_icerisinde", "Site içi"],
  ["otopark", "Otopark"],
];

export default function IlanKarti({ ilan }) {
  const ozellikler = OZELLIK_ETIKETLERI.filter(([k]) => ilan[k]).map(([, ad]) => ad);
  return (
    <Link
      to={`/ilan/${ilan.ilan_id}`}
      className="group flex w-full flex-col rounded-xl border border-cizgi bg-yuzey p-4 transition hover:border-marka/40 hover:shadow-md"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <KaynakRozeti kaynak={ilan.kaynak} className="mb-1.5" />
          <h3 className="font-semibold text-metin group-hover:text-marka">
            {ilan.oda_sayisi} {ilan.ev_tipi} · {ilan.brut_m2} m²
          </h3>
          <p className="truncate text-sm text-metin-ikincil">
            {ilan.ilce}, {ilan.il}
          </p>
        </div>
        <UyariRozeti uyari={ilan.uyari} />
      </div>

      <p className="mt-2 text-xs text-metin-ikincil">
        {binaYasiMetni(ilan.bina_yasi)} · {katMetni(ilan.bulundugu_kat, ilan.toplam_kat)} · {ilan.isitma}
      </p>
      {ozellikler.length > 0 && (
        <ul className="mt-2 flex flex-wrap gap-1.5" aria-label="Özellikler">
          {ozellikler.map((o) => (
            <li key={o} className="rounded-md bg-zemin px-2 py-0.5 text-xs text-metin-ikincil">
              {o}
            </li>
          ))}
        </ul>
      )}

      <div className="mt-auto flex items-end justify-between gap-2 pt-4">
        <div>
          <p className="text-xl font-bold tabular text-metin">
            {tl(ilan.kira)}
            <span className="text-sm font-normal text-metin-ikincil"> /ay</span>
          </p>
        </div>
        <p className="text-right text-xs text-metin-ikincil">
          Adil kira tahmini
          <br />
          <span className="text-sm font-semibold tabular text-metin">{tl(ilan.tahmini_adil_kira)}</span>
        </p>
      </div>
    </Link>
  );
}
