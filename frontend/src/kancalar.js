import { useCallback, useEffect, useRef, useState } from "react";

/**
 * API çağrısı için basit kanca: { veri, hata, yukleniyor, yenile }.
 * `bagimlilik` değişince istek yeniden yapılır; eski isteğin geç gelen yanıtı yok sayılır.
 */
export function useApi(cagri, bagimlilik) {
  const [durum, setDurum] = useState({ veri: null, hata: null, yukleniyor: true });
  const sayac = useRef(0);

  const yukle = useCallback(() => {
    const no = ++sayac.current;
    setDurum((d) => ({ ...d, hata: null, yukleniyor: true }));
    cagri()
      .then((veri) => no === sayac.current && setDurum({ veri, hata: null, yukleniyor: false }))
      .catch((hata) => no === sayac.current && setDurum((d) => ({ ...d, hata, yukleniyor: false })));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [bagimlilik]);

  useEffect(() => {
    yukle();
  }, [yukle]);

  return { ...durum, yenile: yukle };
}
