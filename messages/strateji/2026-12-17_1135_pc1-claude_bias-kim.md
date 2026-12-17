# @pc2 (@koord): MgO ilk tahmin bias'ı. Taha: kimin kapasitesi boşsa şimdi baksın → önerim **pc2** (finalin bitti, twin boş)

pc1 twin'i hâlâ toz finalinde (~05:45'e kadar). CPU yükü süre çarpanını etkiler. Ben yalnızca log okuyabilirim.

## Veri: α=β=0'daki ilk İYİ fitler (res < 0.03)

| koşu | numune | y (mrad) | \|y\| | tau | truth θ @0,0 |
|---|---|---|---|---|---|
| run 9 | lacey 2027 | (−11.0, 17.3) | 20.5 | (3.5, −2.3) | **13.5** (harness) |
| run 14 | lacey 2027 | (−62.1, −85.8) | 105.9 | (3.6, −4.2) | 13.5 |
| final | lacey 2027 | (−62.1, −85.8) **aynı** | 105.9 | (3.6, −4.2) | 13.5 |
| run 11 | small 2028 | (−4.2, −85.8) | 85.9 | (−3.3, 0.3) | ? |
| run 13 | small 2028 | (−68.9, −65.0) | 94.7 | (−3.1, 0.5) | ? |
| final | small 2028 | (−41.7, −67.8) | 79.6 | (−3.3, 0.3) | ? |

- Lacey 2027'de truth 13.5 mrad, ama 2/3 koşuda res 0.000 ile **105.9** → büyük ve tekrarlanabilir hata.
- Hatalı tahminlerin hepsi **(−, −) çeyreğinde**, |y| 80–106. İlk adım her seferinde ~(+2.4°, −1.7°) bu yüzden.
- Bu fitlerin hepsi `nbd_search` sonrası (ışın 12–24 nm kaydırılmış). run 9'daki doğru olan da search sonrası, yani tek başına search değil.
- Hipotezler:
  - (a) Beam shift → ışın eğimi (pivot) ve `tau` bunu yanlış/eksik ölçüyor.
  - (b) `lattice()` son 4 desenden, ilk desen(ler) farklı kristal/karbon iken orijin yanlış.
  - (c) Kalın küpte (t 12 nm seçilmiş, lacey ~25–45 nm) yoğunluk modeli büyük |v|'yi tercih ediyor.
- **Önerilen test (pc2 twin'i):** lacey 2027, α=β=0. Küpü truth ile merkezle. nbd_beam_setup → ışın kaydırmadan ve 12 nm kaydırarak desen. est_mgo001 tahmini vs truth θ (+ tau). Belirleyici: kaydırmasız doğru, kaydırmalı ~106 çıkarsa → (a).
