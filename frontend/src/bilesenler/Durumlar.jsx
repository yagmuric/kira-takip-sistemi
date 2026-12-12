// Yükleniyor / hata / boş sonuç durumları

export function Yukleniyor({ metin = "Yükleniyor…" }) {
  return (
    <div className="flex items-center justify-center gap-3 py-16 text-metin-ikincil" role="status" aria-live="polite">
      <span className="h-5 w-5 animate-spin rounded-full border-2 border-cizgi border-t-marka" aria-hidden="true" />
      {metin}
    </div>
  );
}

export function HataKutusu({ hata, yenidenDene }) {
  return (
    <div className="rounded-xl border border-yuksek/30 bg-yuksek-zemin p-4 text-yuksek" role="alert">
      <p className="font-semibold">Bir sorun oluştu</p>
      <p className="mt-1 text-sm">{hata?.message || String(hata)}</p>
      {yenidenDene && (
        <button
          type="button"
          onClick={yenidenDene}
          className="mt-3 rounded-lg bg-yuzey px-3 py-1.5 text-sm font-medium text-metin shadow-sm hover:bg-zemin"
        >
          Tekrar dene
        </button>
      )}
    </div>
  );
}

export function KartIskeleti() {
  return (
    <div className="h-48 animate-pulse rounded-xl border border-cizgi bg-yuzey p-4" aria-hidden="true">
      <div className="h-4 w-2/3 rounded bg-zemin" />
      <div className="mt-2 h-3 w-1/3 rounded bg-zemin" />
      <div className="mt-6 h-3 w-1/2 rounded bg-zemin" />
      <div className="mt-10 h-6 w-1/3 rounded bg-zemin" />
    </div>
  );
}
