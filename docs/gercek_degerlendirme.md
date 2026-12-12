# Gerçek İlanlarda İlk Değerlendirme

Model yalnızca sentetik veriyle eğitildi. Bu bölüm, modelin gerçek kiralık ilanlarda nasıl davrandığına ilk bakıştır.

## Yöntem

- **Örneklem:** Çanakkale'den 31 kiralık konut ilanı, 5–12 Aralık 2026 arasında bir ilan sitesinde yayımlanan ilanlardan elle derlendi. Otomatik veri çekme kullanılmadı.
- **Dağılım:** Merkez 14, Biga 6, Lapseki 5, Gelibolu 4, Çan 2.
- **Dönüştürme:** İlan sayfasından kopyalanan metin `ml/ilan_ayristir.py` ile şablona çevrildi. Satıcı bilgileri alınmadı.
  - Bina yaşı aralığının ortası alındı ("21-25 arası" → 23).
  - Buçuklu oda bir alt sınıfa yuvarlandı ("1.5+1" → 1+1).
  - Giriş ve bahçe katı 0, bodrum ve kot −1 kabul edildi.
- **Ölçü:** Gerçek ilanlarda "adil kira" bilinmez; yalnızca ev sahibinin istediği fiyat görülür. Bu yüzden ilan fiyatı ile model tahmini arasındaki fark ölçüldü. Bu, sentetik testteki `MAPE_ilan` ile aynı tanımdır: |tahmin − ilan| / ilan.
- **Kıyas:** Naif taban: ilçe m² kirası × brüt m².
- **Betik:** `python -m ml.gercek_degerlendirme`
- **Çıktılar:** `docs/gercek_ilan_sonuclari.csv`, `docs/gercek_ilce_ozeti.csv`, figürler 19–20.

## Sonuçlar

| Ölçü | Sentetik test (800 ilan) | Gerçek ilanlar (31) |
|---|---|---|
| Model: ortalama yüzde fark (MAPE_ilan) | %9,8 | **%15,9** |
| Model: medyan yüzde fark | — | **%11,1** |
| Naif taban: ortalama yüzde fark | %17,0 | %17,7 |
| Naif taban: medyan yüzde fark | — | %19,2 |
| İlan fiyatı tahminin ±%10 içinde | — | %48 |

Uyarı dağılımı: 19 Uygun, 3 Biraz yüksek, 9 Yüksek.

![İlan fiyatı ve model tahmini](figurler/19_gercek_ilan_tahmin.png)

### İlçelere göre

| İlçe | İlan | Referans m² kirası (TL) | İlanlarda medyan m² kirası (TL) | Medyan fark (ilan − tahmin) | Model fiyattan yüksek tahmin etti |
|---|---|---|---|---|---|
| Merkez | 14 | 342 | 330 | −%8 | 14'te 11 |
| Biga | 6 | 217 | 216 | %0 | 6'da 3 |
| Gelibolu | 4 | 280 | 358 | +%2 | 4'te 1 |
| Lapseki | 5 | 240 | 300 | +%17 | 5'te 1 |
| Çan | 2 | 205 | 282 | +%26 | 2'de 0 |

![İlçelere göre fark](figurler/20_gercek_ilce_fark.png)

## Yorum

1. **Gerçek veride hata beklendiği gibi arttı.** Ortalama fark sentetik testteki %9,8'den %15,9'a çıktı. Bunun iki kaynağı var:
   - Gerçek fiyatlarda modelin göremediği etkenler daha fazla: manzara, tadilat, pazarlık payı. Lapseki'de neredeyse aynı iki daire (2+1, 80 m², 1 yaşında) 23.000 ve 15.500 TL'ye ilanda.
   - Model gerçek veriyi hiç görmedi.
2. **Model yine de naif tabandan iyi.** Medyan fark model için %11,1, naif taban için %19,2. Özellik çarpanları gerçek ilanlarda da işe yarıyor.
3. **Sapma ilçeye bağlı.**
   - Biga'da referans m² kirası ilanlarla örtüşüyor (217 ve 216 TL) ve model isabetli.
   - Lapseki, Çan ve Gelibolu'da ilanlarda görülen m² kirası referanstan belirgin şekilde yüksek. Model bu ilçeleri ucuz buluyor.
   - Merkez'de referans ilanlarla yakın (342 ve 330 TL), ama model yine de 14 ilanın 11'inde fiyattan yüksek tahmin ediyor. Bunun ilçe referansından değil özellik çarpanlarından (örneğin büyüklük ya da eşya etkisi) kaynaklandığı düşünülüyor. Daha fazla ilanla incelenmeli.
4. **Sonuç:** Referans verideki ilçeler arası fark, gerçek ilanlardaki farktan büyük görünüyor. Bu, ikinci dönemde modelin gerçek ilanlarla yeniden kalibre edilmesi için somut bir gerekçe.

## Sınırlılıklar

- 31 ilan küçük bir örneklem. Ortalama yüzde farkın %95 güven aralığı yaklaşık ±5 puan (%11–21). Çan (2 ilan) ve Gelibolu (4 ilan) sonuçları yalnızca yön gösterir.
- İlanlar tek bir siteden, tek bir haftada toplandı. Fiyatlar pazarlık öncesi istenen fiyatlardır; gerçekleşen kira değildir.
- Bir ilan (Lapseki, 1+0, 35 m², eşyalı, 20.000 TL) tahminden %130 pahalı. Bu ilan farklı türde bir kiralama olabilir (öğrenciye dönemlik, yazlık) ve kontrol edilecek. Bu tür uç değerlerden etkilenmemek için medyan değerler de verildi.
