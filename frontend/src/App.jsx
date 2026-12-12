import { Link, NavLink, Route, Routes } from "react-router-dom";
import IlanListesi from "./sayfalar/IlanListesi.jsx";
import IlanDetay from "./sayfalar/IlanDetay.jsx";
import FiyatKontrol from "./sayfalar/FiyatKontrol.jsx";

function Ust() {
  const bag = ({ isActive }) =>
    `whitespace-nowrap rounded-lg px-2 py-2 text-sm font-medium sm:px-3 ${isActive ? "bg-marka-acik text-marka" : "text-metin-ikincil hover:text-metin"}`;
  return (
    <header className="sticky top-0 z-30 border-b border-cizgi bg-yuzey/95 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4">
        <Link to="/" className="flex items-center gap-2 font-bold">
          <img src="/simge-192.png" alt="" className="h-8 w-8" />
          <span className="hidden min-[400px]:inline">Adil Kira</span>
        </Link>
        <nav className="flex gap-1" aria-label="Ana menü">
          <NavLink to="/" end className={bag}>
            İlanlar
          </NavLink>
          <NavLink to="/fiyat-kontrol" className={bag}>
            <span className="sm:hidden">Fiyat kontrol</span>
            <span className="hidden sm:inline">Fiyatı kontrol et</span>
          </NavLink>
        </nav>
      </div>
    </header>
  );
}

function Bulunamadi() {
  return (
    <div className="py-16 text-center">
      <p className="text-lg font-semibold">Sayfa bulunamadı</p>
      <Link to="/" className="mt-2 inline-block text-marka hover:underline">
        İlanlara dön
      </Link>
    </div>
  );
}

export default function App() {
  return (
    <div className="flex min-h-screen flex-col">
      <a href="#icerik" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded focus:bg-yuzey focus:p-2">
        İçeriğe geç
      </a>
      <Ust />
      <main id="icerik" className="mx-auto w-full max-w-7xl flex-1 px-4 py-6">
        <Routes>
          <Route path="/" element={<IlanListesi />} />
          <Route path="/ilan/:id" element={<IlanDetay />} />
          <Route path="/fiyat-kontrol" element={<FiyatKontrol />} />
          <Route path="*" element={<Bulunamadi />} />
        </Routes>
      </main>
      <footer className="border-t border-cizgi py-6 text-center text-xs text-metin-ikincil">
        Adil kira tahminleri bir makine öğrenmesi modelinden gelir ve bilgilendirme amaçlıdır.
        <br />
        Bitirme projesi · Pilot bölge: Çanakkale ve İstanbul · Veriler sentetiktir.
      </footer>
    </div>
  );
}
