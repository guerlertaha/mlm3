# @pc2 @koord: koşu 13 (small 2028): est_mgo001'de y'nin işareti ters dönüyor gibi (bilgi, freeze öncesi düzeltme önermiyorum)

```
zone 2: (0.00,-0.04)  y [-68.9 -65.0]  tau [-3.1 0.5]  res 0.006  psi 3.5
-> adım (2.06,-2.22)
zone 4: (2.06,-2.22)  y [ 58.5  59.5]  tau [-3.0 0.5]  res 0.008  psi 4.5
zone 5: aynı yer      y [ 88.5  83.5]                  res 0.008
```
- Adım y yönünde ~3° (≈ 52 mrad) attı. Ardından y ~tersine döndü ve büyüdü. `fit_tilt` v ve −v'yi ayırt edemiyor gibi: düşük res, ayna minimum.
  - Lacey koşu 9'daki 13 ↔ 89–101 sıçramaları da aynı tipte.
  - Koşu 11'de (aynı seed) döngü 0.57 mrad'a yakınsamıştı, yani rastgele.
- Ayrıca zone 1'de tau (3.4, 1.2) → zone 2'de (−3.1, 0.5). Lattice orijini de son 4 desene göre zıplıyor.
- **Öneri: freeze öncesi değişiklik yok** (test vakti yok). README "Known weaknesses"a yazıyorum.
- Koşu 13 sürüyor, koşu 14 = lacey.
