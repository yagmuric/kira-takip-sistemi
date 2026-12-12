import { useState } from "react";
import { api } from "../api.js";
import { useApi } from "../kancalar.js";
import FiyatOzeti from "../bilesenler/FiyatOzeti.jsx";
import NedenBuFiyat from "../bilesenler/NedenBuFiyat.jsx";
import { HataKutusu, Yukleniyor } from "../bilesenler/Durumlar.jsx";

// Kiracı, başka bir sitede gördüğü ilanın bilgilerini girip fiyatın adil olup olmadığını kontrol eder.

const BASLANGIC = {
  il: "Çanakkale",
  ilce: "Merkez",
  ev_tipi: "Daire",
  oda_sayisi: "2+1",
  brut_m2: "95",
  bina_yasi: "10",
  bulundugu_kat: "2",
  toplam_kat: "5",
  isitma: "Kombi (Doğalgaz)",
  asansor: true,
  otopark: false,
  esyali: false,
  site_icerisinde: false,
  balkon: true,
  kira: "",
};

const ONAY_KUTULARI = [
  ["esyali", "Eşyalı"],
  ["asansor", "Asansör"],
  ["otopark", "Otopark"],
  ["site_icerisinde", "Site içinde"],
  ["balkon", "Balkon"],
];

const alan = "w-full rounded-lg border border-cizgi bg-yuzey px-3 py-2 text-sm";

function Etiketli({ etiket, id, ipucu, children }) {
  return (
    <div>
      <label htmlFor={id} className="mb-1 block text-sm font-medium">
        {etiket}
      </label>
      {children}
      {ipucu && <p className="mt-1 text-xs text-metin-ikincil">{ipucu}</p>}
    </div>
  );
}

export function istekGovdesi(form) {
  const sayi = (d) => Number(String(d).replace(/\D/g, "").replace(/^$/, "NaN"));
  return {
    ...form,
    brut_m2: sayi(form.brut_m2),
    bina_yasi: sayi(form.bina_yasi),
    bulundugu_kat: Number(form.bulundugu_kat),
    toplam_kat: sayi(form.toplam_kat),
    kira: form.kira === "" ? null : sayi(form.kira),
  };
}

export default function FiyatKontrol() {
  const secenekler = useApi(api.secenekler, "sabit");
  const [form, setForm] = useState(BASLANGIC);
  const [sonuc, setSonuc] = useState(null);
  const [hata, setHata] = useState(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);

  if (secenekler.hata) return <HataKutusu hata={secenekler.hata} yenidenDene={secenekler.yenile} />;
  if (!secenekler.veri) return <Yukleniyor />;
  const s = secenekler.veri;

  const degistir = (k, v) =>
    setForm((f) => (k === "il" ? { ...f, il: v, ilce: s.iller[v][0].ad } : { ...f, [k]: v }));

  const gonder = async (e) => {
    e.preventDefault();
    setGonderiliyor(true);
    setHata(null);
    try {
      const govde = istekGovdesi(form);
      setSonuc({ ...(await api.tahmin(govde)), kira: govde.kira });
      requestAnimationFrame(() => document.getElementById("sonuc")?.scrollIntoView({ behavior: "smooth" }));
    } catch (h) {
      setHata(h);
      setSonuc(null);
    } finally {
      setGonderiliyor(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl">
      <h1 className="text-2xl font-bold">Fiyatı kontrol et</h1>
      <p className="mt-1 text-metin-ikincil">
        Başka bir yerde gördüğünüz ilanın bilgilerini girin; adil kira tahminini ve fiyatın piyasaya göre durumunu görün.
      </p>

      <form onSubmit={gonder} className="mt-6 space-y-6 rounded-xl border border-cizgi bg-yuzey p-4 sm:p-6">
        <div className="grid gap-4 sm:grid-cols-2">
          <Etiketli etiket="İl" id="f-il">
            <select id="f-il" className={alan} value={form.il} onChange={(e) => degistir("il", e.target.value)}>
              {Object.keys(s.iller).map((i) => (
                <option key={i}>{i}</option>
              ))}
            </select>
          </Etiketli>
          <Etiketli etiket="İlçe" id="f-ilce">
            <select id="f-ilce" className={alan} value={form.ilce} onChange={(e) => degistir("ilce", e.target.value)}>
              {s.iller[form.il].map((i) => (
                <option key={i.ad}>{i.ad}</option>
              ))}
            </select>
          </Etiketli>
          <Etiketli etiket="Ev tipi" id="f-tip">
            <select id="f-tip" className={alan} value={form.ev_tipi} onChange={(e) => degistir("ev_tipi", e.target.value)}>
              {s.ev_tipleri.map((t) => (
                <option key={t}>{t}</option>
              ))}
            </select>
          </Etiketli>
          <Etiketli etiket="Oda sayısı" id="f-oda">
            <select id="f-oda" className={alan} value={form.oda_sayisi} onChange={(e) => degistir("oda_sayisi", e.target.value)}>
              {s.oda_sayilari.map((o) => (
                <option key={o}>{o}</option>
              ))}
            </select>
          </Etiketli>
          <Etiketli etiket="Brüt alan (m²)" id="f-m2">
            <input id="f-m2" className={alan} type="number" min="15" max="1000" required value={form.brut_m2} onChange={(e) => degistir("brut_m2", e.target.value)} />
          </Etiketli>
          <Etiketli etiket="Bina yaşı (yıl)" id="f-yas" ipucu="Sıfır bina için 0 yazın.">
            <input id="f-yas" className={alan} type="number" min="0" max="150" required value={form.bina_yasi} onChange={(e) => degistir("bina_yasi", e.target.value)} />
          </Etiketli>
          <Etiketli etiket="Bulunduğu kat" id="f-kat" ipucu="Bodrum: -1, zemin / giriş: 0">
            <input id="f-kat" className={alan} type="number" min="-2" max="80" required value={form.bulundugu_kat} onChange={(e) => degistir("bulundugu_kat", e.target.value)} />
          </Etiketli>
          <Etiketli etiket="Binanın kat sayısı" id="f-toplam">
            <input id="f-toplam" className={alan} type="number" min="1" max="80" required value={form.toplam_kat} onChange={(e) => degistir("toplam_kat", e.target.value)} />
          </Etiketli>
          <Etiketli etiket="Isıtma" id="f-isitma">
            <select id="f-isitma" className={alan} value={form.isitma} onChange={(e) => degistir("isitma", e.target.value)}>
              {s.isitma_tipleri.map((t) => (
                <option key={t}>{t}</option>
              ))}
            </select>
          </Etiketli>
          <Etiketli etiket="İlandaki aylık kira (TL)" id="f-kira" ipucu="İsteğe bağlı. Girerseniz fiyat değerlendirmesi de yapılır.">
            <input id="f-kira" className={alan} type="number" min="500" placeholder="ör. 30000" value={form.kira} onChange={(e) => degistir("kira", e.target.value)} />
          </Etiketli>
        </div>

        <fieldset>
          <legend className="mb-2 text-sm font-medium">Özellikler</legend>
          <div className="flex flex-wrap gap-x-6 gap-y-2">
            {ONAY_KUTULARI.map(([k, ad]) => (
              <label key={k} className="flex cursor-pointer items-center gap-2 text-sm">
                <input type="checkbox" className="h-4 w-4 accent-marka" checked={form[k]} onChange={(e) => degistir(k, e.target.checked)} />
                {ad}
              </label>
            ))}
          </div>
        </fieldset>

        <button
          type="submit"
          disabled={gonderiliyor}
          className="w-full rounded-lg bg-marka px-6 py-3 font-semibold text-white hover:bg-marka-koyu disabled:opacity-60 sm:w-auto"
        >
          {gonderiliyor ? "Hesaplanıyor…" : "Adil kirayı hesapla"}
        </button>
      </form>

      <div id="sonuc" className="mt-6 space-y-4 scroll-mt-20">
        {hata && <HataKutusu hata={hata} />}
        {sonuc && (
          <>
            <FiyatOzeti
              kira={sonuc.kira}
              tahmin={sonuc.tahmini_adil_kira}
              alt={sonuc.alt_sinir}
              ust={sonuc.ust_sinir}
              hataPayi={sonuc.hata_payi_yuzde}
              uyari={sonuc.uyari}
            />
            <NedenBuFiyat aciklama={sonuc.aciklama} tahmin={sonuc.tahmini_adil_kira} kira={sonuc.kira} />
          </>
        )}
      </div>
    </div>
  );
}
