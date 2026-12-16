import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api.js";
import { useApi } from "../kancalar.js";
import FiyatOzeti from "../bilesenler/FiyatOzeti.jsx";
import NedenBuFiyat from "../bilesenler/NedenBuFiyat.jsx";
import KaynakRozeti from "../bilesenler/KaynakRozeti.jsx";
import { HataKutusu, Yukleniyor } from "../bilesenler/Durumlar.jsx";
import { binaYasiMetni, katMetni } from "../bicim.js";

const varYok = (d) => (d ? "Var" : "Yok");

export default function IlanDetay() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { veri: ilan, hata, yukleniyor, yenile } = useApi(() => api.ilan(id), id);

  const geri = (
    <button
      type="button"
      onClick={() => (window.history.length > 1 ? navigate(-1) : navigate("/"))}
      className="mb-4 text-sm text-marka hover:underline"
    >
      ← İlanlara dön
    </button>
  );

  if (hata) {
    return (
      <div>
        {geri}
        {hata.durum === 404 ? (
          <div className="rounded-xl border border-cizgi bg-yuzey p-10 text-center">
            <p className="font-medium">Bu ilan bulunamadı.</p>
            <Link to="/" className="mt-2 inline-block text-sm text-marka hover:underline">
              Tüm ilanlar
            </Link>
          </div>
        ) : (
          <HataKutusu hata={hata} yenidenDene={yenile} />
        )}
      </div>
    );
  }
  if (yukleniyor || !ilan) return <Yukleniyor metin="İlan yükleniyor…" />;

  const ozellikler = [
    ["Oda sayısı", ilan.oda_sayisi],
    ["Brüt alan", `${ilan.brut_m2} m²`],
    ["Ev tipi", ilan.ev_tipi],
    ["Bina yaşı", binaYasiMetni(ilan.bina_yasi)],
    ["Kat", katMetni(ilan.bulundugu_kat, ilan.toplam_kat)],
    ["Isıtma", ilan.isitma],
    ["Eşya", ilan.esyali ? "Eşyalı" : "Eşyasız"],
    ["Asansör", varYok(ilan.asansor)],
    ["Otopark", varYok(ilan.otopark)],
    ["Site içinde", ilan.site_icerisinde ? "Evet" : "Hayır"],
    ["Balkon", varYok(ilan.balkon)],
  ];

  return (
    <article>
      {geri}
      <header className="mb-4">
        <KaynakRozeti kaynak={ilan.kaynak} className="mb-2" />
        <p className="text-sm text-metin-ikincil">
          {ilan.ilce}, {ilan.il} · İlan no {ilan.ilan_id}
        </p>
        <h1 className="text-2xl font-bold">
          {ilan.oda_sayisi} {ilan.ev_tipi} · {ilan.brut_m2} m²
        </h1>
        <p className="mt-1 text-sm text-metin-ikincil">
          {ilan.kaynak === "gercek"
            ? "Kaynak: sahibinden.com (Aralık 2026), elle derlendi. Model bu ilanı eğitimde görmedi; tahmin modelin gerçek bir sınavıdır."
            : "Örnek ilan: modeli geliştirmek için üretilmiş sentetik veridir."}
        </p>
      </header>

      <div className="grid gap-4 lg:grid-cols-[1fr_20rem]">
        <div className="space-y-4">
          <FiyatOzeti
            kira={ilan.kira}
            tahmin={ilan.tahmini_adil_kira}
            alt={ilan.alt_sinir}
            ust={ilan.ust_sinir}
            hataPayi={ilan.hata_payi_yuzde}
            uyari={ilan.uyari}
          />
          <NedenBuFiyat aciklama={ilan.aciklama} tahmin={ilan.tahmini_adil_kira} kira={ilan.kira} />
        </div>

        <aside className="h-fit rounded-xl border border-cizgi bg-yuzey p-4 sm:p-6">
          <h2 className="mb-3 text-lg font-semibold">Özellikler</h2>
          <dl className="divide-y divide-cizgi text-sm">
            {ozellikler.map(([ad, deger]) => (
              <div key={ad} className="flex justify-between gap-4 py-2">
                <dt className="text-metin-ikincil">{ad}</dt>
                <dd className="text-right font-medium">{deger}</dd>
              </div>
            ))}
          </dl>
        </aside>
      </div>
    </article>
  );
}
