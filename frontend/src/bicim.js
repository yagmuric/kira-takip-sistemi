// Türkçe sayı ve metin biçimlendirme yardımcıları

const tlBicimi = new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 0 });

/** 36000 -> "36.000 TL" */
export function tl(deger) {
  if (deger === null || deger === undefined || Number.isNaN(deger)) return "—";
  return `${tlBicimi.format(Math.round(deger))} TL`;
}

/** 9.1 -> "+%9,1" ; -3 -> "−%3" */
export function yuzde(deger, { isaret = true, ondalik = 1 } = {}) {
  const mutlak = Math.abs(deger).toLocaleString("tr-TR", {
    minimumFractionDigits: 0,
    maximumFractionDigits: ondalik,
  });
  if (!isaret) return `%${mutlak}`;
  if (deger > 0) return `+%${mutlak}`;
  if (deger < 0) return `−%${mutlak}`;
  return `%${mutlak}`;
}

/** Kat bilgisini okunur metne çevirir. */
export function katMetni(kat, toplam) {
  const ad = kat < 0 ? "Bodrum kat" : kat === 0 ? "Zemin kat" : `${kat}. kat`;
  return `${ad} / ${toplam} katlı`;
}

export function binaYasiMetni(yas) {
  return yas === 0 ? "Sıfır bina" : `${yas} yıllık`;
}
