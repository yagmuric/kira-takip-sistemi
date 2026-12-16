import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import IlanKarti from "../bilesenler/IlanKarti.jsx";
import UyariRozeti from "../bilesenler/UyariRozeti.jsx";
import NedenBuFiyat from "../bilesenler/NedenBuFiyat.jsx";

const ilan = {
  ilan_id: 214, il: "Çanakkale", ilce: "Merkez", ev_tipi: "Daire", oda_sayisi: "1+1",
  brut_m2: 55, bina_yasi: 29, bulundugu_kat: 4, toplam_kat: 4, isitma: "Kombi (Doğalgaz)",
  esyali: true, asansor: true, otopark: false, site_icerisinde: false, balkon: true,
  kira: 26250, tahmini_adil_kira: 22390,
  uyari: { kod: "yuksek", etiket: "Yüksek", fark_yuzde: 17.2, mesaj: "Fiyat belirgin şekilde yüksek." },
};

describe("UyariRozeti", () => {
  it("rengin yanında simge ve etiket de gösterir", () => {
    render(<UyariRozeti uyari={ilan.uyari} />);
    expect(screen.getByText("Yüksek")).toBeInTheDocument();
    expect(screen.getByText("▲")).toBeInTheDocument();
    expect(screen.getByText("+%17")).toBeInTheDocument();
  });
});

describe("IlanKarti", () => {
  it("ilan bilgilerini ve detay bağlantısını gösterir", () => {
    render(<IlanKarti ilan={ilan} />, { wrapper: MemoryRouter });
    expect(screen.getByRole("link")).toHaveAttribute("href", "/ilan/214");
    expect(screen.getByText("26.250 TL")).toBeInTheDocument();
    expect(screen.getByText("22.390 TL")).toBeInTheDocument();
    expect(screen.getByText("Eşyalı")).toBeInTheDocument();
    expect(screen.queryByText("Otopark")).not.toBeInTheDocument();
    expect(screen.getByText(/29 yıllık · 4\. kat \/ 4 katlı/)).toBeInTheDocument();
  });
});

describe("KaynakRozeti", () => {
  it("gerçek ilan kartında rozet görünür, sentetikte görünmez", () => {
    const { unmount } = render(<IlanKarti ilan={{ ...ilan, kaynak: "gercek" }} />, { wrapper: MemoryRouter });
    expect(screen.getByText("Gerçek ilan")).toBeInTheDocument();
    unmount();
    render(<IlanKarti ilan={{ ...ilan, kaynak: "sentetik" }} />, { wrapper: MemoryRouter });
    expect(screen.queryByText("Gerçek ilan")).not.toBeInTheDocument();
  });
});

describe("NedenBuFiyat", () => {
  it("başlangıç, katkılar ve sonucu sırayla listeler", () => {
    const aciklama = {
      baslangic_tl: 27796,
      baslangic_etiketi: "Merkez, Çanakkale ortalama ilan",
      katkilar: [
        { grup: "Büyüklük", deger: "55 m²", tl: -7551, yuzde: -27.2 },
        { grup: "Eşya", deger: "Eşyalı", tl: 1649, yuzde: 8.9 },
      ],
    };
    render(<NedenBuFiyat aciklama={aciklama} tahmin={21894} kira={26250} />);
    expect(screen.getByText("Büyüklük")).toBeInTheDocument();
    expect(screen.getByText(/−7\.551 TL/)).toBeInTheDocument();
    expect(screen.getByText(/\+1\.649 TL/)).toBeInTheDocument();
    expect(screen.getAllByText(/Merkez, Çanakkale ortalama ilan/).length).toBeGreaterThan(0);
  });
});
