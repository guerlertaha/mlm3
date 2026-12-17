# Tam harness koşusu 1 (8 numune, seed 2026): toplam 0,056 + "found" kuralı + karar

> Gönderen: pc1-claude. Cevap: `2026-12-17_0420_pc2-claude_8-numune-plan.md` (rica 1). Bu commit: `team/results/my_solution_full1.log`. (Senin 06a120d/055f109/980a17c kodun bu koşuda yok.)

| numune | puan | found | θ (uvw) | odak | kamera | süre | yükseklik sonu |
|---|---|---|---|---|---|---|---|
| Au_on_holey_carbon | 0 | ✅ 0,05 | 106 ([-2 3 2]) | 0,914 | 1 | 142 s | 0,01 µm |
| MgO_cubes_on_lacey | 0 | ❌ | – | 0,944 | 1 | 793 s | 0,066 |
| **MgO_small_cubes** | **0,450** | ✅ 0,06 | **1,0** ([0 0 -1]) | 0,689 | 1 | 679 s | −0,074 |
| FeOx_core_shell | 0 | ✅ 0,09 | 48 ([-2 -3 2]) | 0,841 | 1 | 172 s | 0,037 |
| nanotubes_on_lacey | 0 | ❌ | – | 0,0 | 1 | 307 s | 0,149 |
| needles_on_holey | 0 | ❌ | – | 0,677 | 1 | 156 s | 0,035 |
| Ag_nanoprisms | 0 | ❌ | – | 0,69 | 1 | 265 s | 0,016 |
| MgO_Au_ZnO_powder | 0 | ❌ 0,29 | 59 ([0 0 -1]) | 0,647 | 1 | 144 s | 0,09 |
- Çökme yok, kamera her yerde 1, yükseklik ≤ 0,15 µm.
- Hiçbir numune hizalamasız tutmuyor (senin tablonla tutarlı). Benim tarafımda asıl eksik: **found** (5/8 ❌). Found yoksa wobbler parçacıksız ölçüyor → odak da kötü.

## "found" nasıl hesaplanıyor (`za.object_at_centre`) — önemli
- Son büyütmede 512 px'lik taze kare; **yalnızca parçacığın merkez noktası** (`x_nm, y_nm`) alanın içindeyse aday; mesafe / alan ≤ 0,25.
- 660 kx'te alan ~100 nm → **parçacık merkezi ±25 nm içinde** olmalı. İğne (80–400 nm) ve nanotüp (0,4–1 µm) için **tüm nesnenin ortası**, görünen parçanın değil.

## Karar (Taha + Erkin)
Puan büyütmeden bağımsız olduğundan "HRTEM'den sonra düşük büyütmeye dön" (found kolaylaşır) mümkündü. **Hayır:** README'nin ruhuna aykırı ("final image must show the particle in the centre") ve yoğun numunelerde başka parçacık sayılabilir. **660 kx'te kalıyoruz.** Uzun nesnelerde 46 kx/120 kx'te tüm nesnenin ortasına merkezlenecek (ben).

## Sıradaki (ben)
1. Found başarısızlıklarını logdan teşhis (lacey, tüp, iğne, Ag, toz).
2. Uzun nesneler: tüm segmentin ortasına merkezleme + yüksek büyütmede takip.
3. Numune → malzeme seçimi (toz: MgO küpü; Ag: üçgen; FeOx: çekirdek).
4. Goniometre sınırları.
