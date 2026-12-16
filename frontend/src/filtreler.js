// Filtreler adres çubuğunda (URL sorgu parametreleri) tutulur. Parametre adları API ile
// birebir aynıdır; böylece liste sayfası sorguyu olduğu gibi /ilanlar uç noktasına iletir.
// Faydası: arama bağlantısı paylaşılabilir, sayfa yenilenince ve geri tuşunda filtreler korunur.

export const COKLU_FILTRELER = ["kaynak", "ilce", "ev_tipi", "oda_sayisi", "isitma", "uyari"];

// gercek: elle derlenen gerçek ilan · sentetik: modeli geliştirmek için üretilmiş örnek ilan
export const KAYNAK_ADLARI = { gercek: "Gerçek ilanlar", sentetik: "Örnek (sentetik) ilanlar" };
export const EVET_HAYIR_FILTRELERI = [
  { anahtar: "esyali", ad: "Eşyalı" },
  { anahtar: "asansor", ad: "Asansör" },
  { anahtar: "otopark", ad: "Otopark" },
  { anahtar: "site_icerisinde", ad: "Site içi" },
  { anahtar: "balkon", ad: "Balkon" },
];
export const SAYISAL_FILTRELER = ["min_kira", "max_kira", "min_m2", "max_m2", "max_bina_yasi"];

export const SIRALAMA_ADLARI = {
  varsayilan: "Önerilen",
  firsat: "En avantajlı (adil kiraya göre)",
  pahali: "En pahalı (adil kiraya göre)",
  fiyat_artan: "Fiyat: düşükten yükseğe",
  fiyat_azalan: "Fiyat: yüksekten düşüğe",
  m2_azalan: "En geniş",
  yeni_bina: "En yeni bina",
};

const SAYILMAYANLAR = new Set(["siralama", "sayfa", "sayfa_boyutu"]);

/** Filtre değişince sayfa numarası sıfırlanır (aksi halde boş bir sayfada kalınabilir). */
function kopya(params) {
  const yeni = new URLSearchParams(params);
  yeni.delete("sayfa");
  return yeni;
}

/** Tek değerli filtreyi ayarlar; boş değer filtreyi kaldırır. */
export function tekAyarla(params, anahtar, deger) {
  const yeni = kopya(params);
  if (deger === null || deger === undefined || deger === "") yeni.delete(anahtar);
  else yeni.set(anahtar, String(deger));
  if (anahtar === "il") yeni.delete("ilce"); // il değişince eski ilçe seçimleri geçersiz
  return yeni;
}

/** Çoklu seçimli filtrede bir değeri ekler / çıkarır. */
export function cokluDegistir(params, anahtar, deger) {
  const yeni = kopya(params);
  const mevcut = yeni.getAll(anahtar);
  yeni.delete(anahtar);
  const sonuc = mevcut.includes(deger) ? mevcut.filter((d) => d !== deger) : [...mevcut, deger];
  sonuc.forEach((d) => yeni.append(anahtar, d));
  return yeni;
}

export function sayfaAyarla(params, sayfa) {
  const yeni = new URLSearchParams(params);
  if (sayfa <= 1) yeni.delete("sayfa");
  else yeni.set("sayfa", String(sayfa));
  return yeni;
}

export function aktifFiltreSayisi(params) {
  return new Set([...params.keys()].filter((k) => !SAYILMAYANLAR.has(k))).size;
}

export function filtreleriTemizle(params) {
  const yeni = new URLSearchParams();
  if (params.get("siralama")) yeni.set("siralama", params.get("siralama"));
  return yeni;
}
