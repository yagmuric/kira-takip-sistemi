import { describe, expect, it } from "vitest";
import { binaYasiMetni, katMetni, tl, yuzde } from "../bicim.js";
import {
  aktifFiltreSayisi,
  cokluDegistir,
  filtreleriTemizle,
  sayfaAyarla,
  tekAyarla,
} from "../filtreler.js";
import { farkMetni } from "../bilesenler/UyariRozeti.jsx";
import { adimlariHazirla } from "../bilesenler/NedenBuFiyat.jsx";
import { istekGovdesi } from "../sayfalar/FiyatKontrol.jsx";

describe("biçimlendirme", () => {
  it("TL tutarını Türkçe binlik ayırıcıyla yazar", () => {
    expect(tl(36000)).toBe("36.000 TL");
    expect(tl(1234.6)).toBe("1.235 TL");
    expect(tl(null)).toBe("—");
  });
  it("yüzdeyi işaretli yazar", () => {
    expect(yuzde(9.14)).toBe("+%9,1");
    expect(yuzde(-3)).toBe("−%3");
    expect(yuzde(0)).toBe("%0");
    expect(yuzde(-6.4, { isaret: false })).toBe("%6,4");
  });
  it("kat ve bina yaşı metinleri", () => {
    expect(katMetni(-1, 4)).toBe("Bodrum kat / 4 katlı");
    expect(katMetni(0, 2)).toBe("Zemin kat / 2 katlı");
    expect(katMetni(3, 8)).toBe("3. kat / 8 katlı");
    expect(binaYasiMetni(0)).toBe("Sıfır bina");
    expect(binaYasiMetni(12)).toBe("12 yıllık");
  });
});

describe("rozet fark metni", () => {
  it("önce yuvarlar, sıfıra işaret koymaz", () => {
    expect(farkMetni(-0.4)).toBe("%0");
    expect(farkMetni(0.3)).toBe("%0");
    expect(farkMetni(16.6)).toBe("+%17");
    expect(farkMetni(-4.5)).toBe("−%4"); // Math.round(-4.5) = -4
  });
});

describe("URL filtreleri", () => {
  it("tek değerli filtre: ayarlar, boşsa siler, sayfayı sıfırlar", () => {
    const p = new URLSearchParams("sayfa=3&min_kira=10000");
    const y = tekAyarla(p, "max_kira", 30000);
    expect(y.get("max_kira")).toBe("30000");
    expect(y.has("sayfa")).toBe(false);
    expect(tekAyarla(y, "min_kira", "").has("min_kira")).toBe(false);
    expect(p.get("sayfa")).toBe("3"); // girdi değiştirilmez
  });
  it("il değişince ilçe seçimleri temizlenir", () => {
    const p = new URLSearchParams("il=İstanbul&ilce=Kadıköy&ilce=Beşiktaş");
    const y = tekAyarla(p, "il", "Çanakkale");
    expect(y.getAll("ilce")).toEqual([]);
    expect(y.get("il")).toBe("Çanakkale");
  });
  it("çoklu filtrede değer eklenir / çıkarılır", () => {
    let p = new URLSearchParams();
    p = cokluDegistir(p, "uyari", "yuksek");
    p = cokluDegistir(p, "uyari", "biraz_yuksek");
    expect(p.getAll("uyari")).toEqual(["yuksek", "biraz_yuksek"]);
    p = cokluDegistir(p, "uyari", "yuksek");
    expect(p.getAll("uyari")).toEqual(["biraz_yuksek"]);
  });
  it("sayfa 1 adreste yazılmaz", () => {
    expect(sayfaAyarla(new URLSearchParams("sayfa=4"), 1).has("sayfa")).toBe(false);
    expect(sayfaAyarla(new URLSearchParams(), 2).get("sayfa")).toBe("2");
  });
  it("aktif filtre sayısı sıralama ve sayfayı saymaz, çoklu değeri bir kez sayar", () => {
    const p = new URLSearchParams("siralama=firsat&sayfa=2&ilce=A&ilce=B&esyali=true");
    expect(aktifFiltreSayisi(p)).toBe(2);
  });
  it("temizle yalnızca sıralamayı korur", () => {
    const y = filtreleriTemizle(new URLSearchParams("siralama=pahali&il=İstanbul&uyari=yuksek"));
    expect(y.toString()).toBe("siralama=pahali");
  });
});

describe("Neden bu fiyat? adımları", () => {
  const aciklama = {
    baslangic_tl: 20000,
    katkilar: [
      { grup: "Büyüklük", deger: "120 m²", tl: 5000, yuzde: 25 },
      { grup: "Bina yaşı", deger: "30 yıllık", tl: -2000, yuzde: -8 },
      { grup: "Eşya", deger: "Eşyalı", tl: 1000, yuzde: 4 },
      { grup: "Kat", deger: "Zemin kat", tl: -500, yuzde: -2 },
    ],
  };
  it("çubuklar bir öncekinin bittiği yerden başlar", () => {
    const a = adimlariHazirla(aciklama, 10);
    expect(a.map((x) => [x.bas, x.bit])).toEqual([
      [20000, 25000],
      [25000, 23000],
      [23000, 24000],
      [24000, 23500],
    ]);
  });
  it("küçük katkılar 'Diğer' satırında birleşir, toplam korunur", () => {
    const a = adimlariHazirla(aciklama, 2);
    expect(a).toHaveLength(3);
    expect(a[2].ad).toBe("Diğer 2 özellik");
    expect(a[2].deger).toBe("Eşyalı, Zemin kat");
    expect(a[2].tl).toBe(500);
    expect(a[2].yuzde).toBeCloseTo((1.04 * 0.98 - 1) * 100, 6);
    expect(a.at(-1).bit).toBe(23500);
  });
});

describe("fiyat kontrol isteği", () => {
  const form = {
    il: "Çanakkale", ilce: "Merkez", ev_tipi: "Daire", oda_sayisi: "2+1",
    brut_m2: "95", bina_yasi: "10", bulundugu_kat: "-1", toplam_kat: "5",
    isitma: "Kombi (Doğalgaz)", kira: "30.000",
    esyali: false, asansor: true, otopark: false, site_icerisinde: false, balkon: true,
  };
  it("metin alanlarını sayıya çevirir", () => {
    const g = istekGovdesi(form);
    expect(g).toMatchObject({ brut_m2: 95, bina_yasi: 10, bulundugu_kat: -1, toplam_kat: 5, kira: 30000 });
    expect(g.asansor).toBe(true);
  });
  it("boş kira null olur, boş sayı NaN olur", () => {
    const g = istekGovdesi({ ...form, kira: "", brut_m2: "" });
    expect(g.kira).toBeNull();
    expect(Number.isNaN(g.brut_m2)).toBe(true);
  });
});
