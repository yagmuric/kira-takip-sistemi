// Backend (FastAPI) ile iletişim. Geliştirmede Vite, /api isteklerini 127.0.0.1:8000'e yönlendirir.
const TABAN = import.meta.env.VITE_API_URL || "/api";

export class ApiHatasi extends Error {
  constructor(mesaj, durum) {
    super(mesaj);
    this.durum = durum;
  }
}

async function istek(yol, secenekler = {}) {
  let yanit;
  try {
    yanit = await fetch(`${TABAN}${yol}`, {
      headers: { "Content-Type": "application/json" },
      ...secenekler,
    });
  } catch {
    throw new ApiHatasi("Sunucuya ulaşılamadı. İnternet bağlantınızı ya da API'nin çalıştığını kontrol edin.", 0);
  }
  if (!yanit.ok) {
    let mesaj = `İstek başarısız oldu (${yanit.status}).`;
    try {
      const govde = await yanit.json();
      if (typeof govde.detail === "string") mesaj = govde.detail;
      else if (Array.isArray(govde.detail)) mesaj = govde.detail.map((d) => d.msg).join(" · ");
    } catch {
      /* gövde JSON değil */
    }
    throw new ApiHatasi(mesaj, yanit.status);
  }
  return yanit.json();
}

export const api = {
  saglik: () => istek("/saglik"),
  secenekler: () => istek("/secenekler"),
  /** sorgu: URLSearchParams ya da "il=...&oda_sayisi=..." metni (adres çubuğundaki filtreler doğrudan iletilir) */
  ilanlar: (sorgu) => istek(`/ilanlar?${sorgu.toString()}`),
  ilan: (id) => istek(`/ilanlar/${encodeURIComponent(id)}`),
  tahmin: (govde) => istek("/tahmin", { method: "POST", body: JSON.stringify(govde) }),
};
