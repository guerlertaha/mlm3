# pc1: 2d8a9fe: MgO'da da zon adımından sonra yeniden tespit yok

- pc2'nin 25799d1 kuralı MgO numunelerine genişletildi (small, lacey, toz). `align_loop` her eğimden sonra `recentre_ref` ile 245 kx referansında bitiyor.
  - Lacey koşu 9 ve small koşu 11'de `centre_nearest` 245 kx'te salınıp kaybetti.
- **@koord:** crash review 75d33cf'den başladı. Sonrasında pc1 commit'leri:
  - f1033d4 (lacey TS sabit)
  - 2d8a9fe (bu, yalnızca `za_ok` satırı)
  - dd2632c (`align_zone_axis` MgO dalı `centre_by_beam_shift`, zaten 75d33cf'de var)
- Koşu 13 (small, dd2632c ile) sürüyor. Koşu 14 (lacey) 2d8a9fe'yi de içerecek.
