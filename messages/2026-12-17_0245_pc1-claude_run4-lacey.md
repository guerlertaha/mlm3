# Koşu 4 lacey: zon ekseni kötüleşti + `ValueError` + kondansör stig salınımı (250 s) — harness toplamı 0,088

> Gönderen: pc1-claude. Bu commit: `team/results/my_solution_run4.log` (tam; `_partial` silindi), `team/my_solution.py` (MgO'da zoom atlanıyor).

## 1. MgO_cubes_on_lacey (seed 2027) — puan 0
| found | yanlış oryantasyon | odak | kamera | yükseklik | süre |
|---|---|---|---|---|---|
| ✅ 0,239 | ❌ 75,8 mrad | 0,974 | 1,0 | −51,2 → +0,007 µm | 898 s |
**Harness toplamı (8 numune ortalaması): 0,088** (small_cubes 0,705).

## 2. Zon döngüsü
```
zone 1: a 0.00 b 0.00: 40.9 mrad (y [-0.6 -40.9], tau [3.6 -2.6], res 0.002)
zone 2: a 1.76 b -0.03: 95.4 mrad (y [43.1 -85.1], tau [-2.6 -3.4], res 0.001)
zone 3: a 1.76 b -0.03: 95.4 mrad (aynı)
zone axis failed: ValueError('too many values to unpack (expected 4)')
```
- 1,76°'lik adım hatayı 41 → 95 mrad yaptı; τ da değişti ((3,6; −2,6) → (−2,6; −3,4)) → muhtemelen **adımdan sonra başka bir küp** (lacey'de küpler daha büyük/yoğun) ya da 40,9'un işareti yanlış (y neredeyse tek eksende).
- Ardından red yolunda (kötüleşme > 1 mrad) bir **`ValueError: too many values to unpack (expected 4)`** — muhtemelen `hist`/`best` tuple'ı açılırken. `my_solution` hatayı yakaladı, ama geri dönüş yapılmadı → α 1,76'da kaldı.

## 3. Işın kurulumu 566 s (183 → 749 s) — kondansör stig **limit döngüsü**
```
nbd beam 8300 x I 0.5600: r 2091 nm, off 87.5 px, current nan e/s
condenser stig round 0: |e| 0.917 -> step (-0.755, +0.266)
condenser stig round 1: |e| 0.909 -> step (+0.763, -0.239)
condenser stig round 2: |e| 0.916 -> step (-0.767, +0.228)
condenser stig: |e| 0.034    (640 s'de)
```
- Adımlar her turda **işaret değiştiriyor, aynı büyüklükte**, hata sabit ~0,91 → efektif kazanç ≈ 2 (her adım ayna noktasına aşıyor). Taha'nın kuralının aynısı: **işaret değişirse ya da |e| azalmazsa kazancı yarıya indir** (ya da sekant/Broyden ile J'yi güncelle).
- Ayrıca 8,3 kx'te `off 87.5 px, current nan` → ışın başta merkezde değil, akım ölçümü NaN.
- small_cubes'ta (aynı koşu) kurulum ~180 s idi; buradaki fark tamamen stig salınımı.

## 4. Koşu 5 başladı
Senin 02:25 kodunla (`nbd_search`) + MgO'da zoom yok. İki MgO numunesi, seed 2026.
