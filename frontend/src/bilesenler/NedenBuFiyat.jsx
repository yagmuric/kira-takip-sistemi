import { tl, yuzde } from "../bicim.js";

// "Neden bu fiyat?" şelale grafiği.
// Başlangıç (ilçedeki ortalama ilan) -> her özelliğin TL katkısı -> tahmini adil kira.
// Her satır metin olarak da okunur (grafik görmeyen kullanıcılar ve küçük ekranlar için).

const GOSTERILEN = 5;

export function adimlariHazirla(aciklama, gosterilen = GOSTERILEN) {
  const ana = aciklama.katkilar.slice(0, gosterilen);
  const kalan = aciklama.katkilar.slice(gosterilen);
  const adimlar = ana.map((k) => ({ ad: k.grup, deger: k.deger, tl: k.tl, yuzde: k.yuzde }));
  if (kalan.length) {
    const tlToplam = kalan.reduce((t, k) => t + k.tl, 0);
    const carpan = kalan.reduce((c, k) => c * (1 + k.yuzde / 100), 1);
    adimlar.push({
      ad: `Diğer ${kalan.length} özellik`,
      deger: kalan.map((k) => k.deger).join(", "),
      tl: tlToplam,
      yuzde: (carpan - 1) * 100,
    });
  }
  // Çubukların başlangıç / bitiş noktaları
  let mevcut = aciklama.baslangic_tl;
  return adimlar.map((a) => {
    const bas = mevcut;
    mevcut += a.tl;
    return { ...a, bas, bit: mevcut };
  });
}

export default function NedenBuFiyat({ aciklama, tahmin, kira }) {
  const adimlar = adimlariHazirla(aciklama);
  const ust = Math.max(aciklama.baslangic_tl, tahmin, kira || 0, ...adimlar.map((a) => Math.max(a.bas, a.bit))) * 1.08;
  const yuzdeKonum = (deger) => `${(deger / ust) * 100}%`;

  const Satir = ({ etiket, alt, cubuk, deger, vurgulu = false }) => (
    <li className="grid grid-cols-1 gap-1 py-2 sm:grid-cols-[minmax(9rem,13rem)_1fr] sm:items-center sm:gap-4">
      <div className="min-w-0">
        <p className={`text-sm ${vurgulu ? "font-semibold" : ""}`}>{etiket}</p>
        {alt && <p className="truncate text-xs text-metin-ikincil">{alt}</p>}
      </div>
      <div className="flex items-center gap-3">
        <div className="relative h-6 flex-1 rounded bg-zemin">
          {cubuk}
          {kira ? (
            <div
              className="absolute inset-y-[-4px] w-0 border-l-2 border-dashed border-metin/70"
              style={{ left: yuzdeKonum(kira) }}
              aria-hidden="true"
            />
          ) : null}
        </div>
        <span className={`w-32 shrink-0 text-right text-xs tabular sm:w-40 sm:text-sm ${vurgulu ? "font-semibold" : "text-metin-ikincil"}`}>
          {deger}
        </span>
      </div>
    </li>
  );

  return (
    <section aria-labelledby="neden-baslik" className="rounded-xl border border-cizgi bg-yuzey p-4 sm:p-6">
      <h2 id="neden-baslik" className="text-lg font-semibold">
        Neden bu fiyat?
      </h2>
      <p className="mt-1 text-sm text-metin-ikincil">
        Başlangıç noktası: <strong className="font-medium text-metin">{aciklama.baslangic_etiketi}</strong>. Evin
        özellikleri bu değeri artırır ya da azaltır.
        <span className="ml-1 inline-flex items-center gap-1">
          <span className="inline-block h-2.5 w-2.5 rounded-sm bg-arti" aria-hidden="true" /> fiyatı artıran
        </span>
        <span className="ml-2 inline-flex items-center gap-1">
          <span className="inline-block h-2.5 w-2.5 rounded-sm bg-eksi" aria-hidden="true" /> azaltan
        </span>
        {kira ? (
          <span className="ml-2 inline-flex items-center gap-1">
            <span className="inline-block h-3 w-0 border-l-2 border-dashed border-metin/70" aria-hidden="true" /> ilan
            fiyatı
          </span>
        ) : null}
      </p>

      <ol className="mt-4 divide-y divide-cizgi">
        <Satir
          etiket="Başlangıç"
          alt={aciklama.baslangic_etiketi}
          deger={tl(aciklama.baslangic_tl)}
          cubuk={<div className="absolute inset-y-0 left-0 rounded bg-notr/60" style={{ width: yuzdeKonum(aciklama.baslangic_tl) }} />}
        />
        {adimlar.map((a) => {
          const sol = Math.min(a.bas, a.bit);
          const genislik = Math.max(Math.abs(a.tl), ust * 0.004);
          const arti = a.tl >= 0;
          return (
            <Satir
              key={a.ad}
              etiket={a.ad}
              alt={a.deger}
              deger={
                <>
                  <span className={arti ? "text-arti" : "text-eksi"}>
                    {arti ? "+" : "−"}
                    {tl(Math.abs(a.tl))}
                  </span>{" "}
                  <span className="text-xs">({yuzde(a.yuzde)})</span>
                </>
              }
              cubuk={
                <div
                  className={`absolute inset-y-0 rounded ${arti ? "bg-arti" : "bg-eksi"}`}
                  style={{ left: yuzdeKonum(sol), width: yuzdeKonum(genislik) }}
                />
              }
            />
          );
        })}
        <Satir
          etiket="Tahmini adil kira"
          vurgulu
          deger={tl(tahmin)}
          cubuk={<div className="absolute inset-y-0 left-0 rounded bg-metin" style={{ width: yuzdeKonum(tahmin) }} />}
        />
      </ol>
      <p className="mt-3 text-xs text-metin-ikincil">
        Katkılar SHAP yöntemiyle hesaplanır ve aynı ilçedeki ortalama ilana göredir. Örneğin "Eşyalı +%9"
        ifadesi, bu evin ilçedeki ortalama ilana göre eşyalı olmasından kaynaklanan farkı gösterir.
      </p>
    </section>
  );
}
