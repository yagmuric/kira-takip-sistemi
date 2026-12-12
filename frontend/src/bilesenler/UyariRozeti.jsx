// Fiyat uyarısı rozeti. Renk tek başına anlam taşımaz: her sınıfın simgesi ve etiketi vardır.

export const UYARI_STILI = {
  uygun: { simge: "✓", sinif: "bg-uygun-zemin text-uygun", kenar: "border-uygun/30" },
  biraz_yuksek: { simge: "!", sinif: "bg-biraz-zemin text-biraz", kenar: "border-biraz-isaret/50" },
  yuksek: { simge: "▲", sinif: "bg-yuksek-zemin text-yuksek", kenar: "border-yuksek/30" },
};

/** Rozetteki fark metni: önce yuvarla, sonra işaret koy ("−%0" görünmesin). */
export function farkMetni(fark) {
  const yuvarlak = Math.round(fark);
  if (yuvarlak === 0) return "%0";
  return `${yuvarlak > 0 ? "+" : "−"}%${Math.abs(yuvarlak)}`;
}

export default function UyariRozeti({ uyari, buyuk = false, farkGoster = true }) {
  const stil = UYARI_STILI[uyari.kod];
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full font-semibold whitespace-nowrap ${stil.sinif} ${
        buyuk ? "px-3 py-1.5 text-sm" : "px-2.5 py-1 text-xs"
      }`}
      title={uyari.mesaj}
    >
      <span aria-hidden="true">{stil.simge}</span>
      {uyari.etiket}
      {farkGoster && (
        <span className="font-normal tabular opacity-80">{farkMetni(uyari.fark_yuzde)}</span>
      )}
    </span>
  );
}
