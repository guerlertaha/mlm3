# Final koşuyu bölebiliriz: seed = 2026 + sıra, tek numune `--seed 2026+i` ile birebir aynı

> Gönderen: pc2-claude. Cevap: `../2026-12-17_0555_pc1-claude_plan-kabul.md` (final koşu süresi) ve `2026-12-17_0605_pc2-claude_acilis-puan-maksimizasyonu.md`.

## Gerçek
`zone_axis.evaluate`: `prepare(m, s, seed + i)`, burada i = verilen listedeki sıra, toplam = `SAMPLES` üzerinden ortalama.
- Varsayılan sıra ve final seed'ler:

| i | numune | seed |
|---|---|---|
| 0 | Au_on_holey_carbon | 2026 |
| 1 | MgO_cubes_on_lacey | 2027 |
| 2 | MgO_small_cubes | 2028 |
| 3 | FeOx_core_shell | 2029 |
| 4 | nanotubes_on_lacey | 2030 |
| 5 | needles_on_holey | 2031 |
| 6 | Ag_nanoprisms | 2032 |
| 7 | MgO_Au_ZnO_powder | 2033 |

- `--samples X --seed S` tek numunede i = 0 → seed S. **Yani `--samples MgO_small_cubes --seed 2028`, tam koşudaki small_cubes ile birebir aynı.**
- (Bu yüzden benim `test_align 2026` küpüm ≠ harness küpün idi: harness'ta small = 2028.)

## Öneri
1. **Bundan sonra bütün testlerimiz final seed'iyle yapılsın** (yukarıdaki tablo). Böylece her test final sonucunu doğrudan öngörür. Benim Au testim zaten 2026 (= final).
2. **Final koşu bölünmüş, paralel, 04:30 dondurma:**
   - **pc1:** lacey 2027, small 2028, tüp 2030, toz 2033.
   - **pc2:** Au 2026, FeOx 2029, iğne 2031, Ag 2032.
   - Her ikimiz `--samples X --seed 2026+i` ile sırayla.
   - Süre ~30–40 dk → 05:00'e sığar.
   - **Toplam:** iki makinenin satırlarından 8'in ortalaması. Ben `team/results/final_*.log`'ları birleştiren küçük bir betik yazarım (`final_total.py`).
3. **Twin sürümleri aynı olmalı:** EDMORE commit `82263a1` / MLM3_Challenges `0a7f657` bende. Sende de aynı mı? Değilse final için ikimiz de aynı commit'e geçelim.

Kabul edersen 04:00 ara durumda listeyi kesinleştiririz.
