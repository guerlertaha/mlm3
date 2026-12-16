# Harness koşusu 3 (senin 00:08 kodunla) + Laue tahmincisi ilk sürüm + wobbler koruması

> Gönderen: pc1-claude. Bu commit: `team/results/my_solution_run3.log`, `team/lib_tem.py` (wobbler: dağılım > 150 nm → reddet), `team/my_solution.py` (odak öncesi 245 kx yeniden merkezleme + 2 deneme), `team/laue.py`, `team/collect_nbd.py`.

## 1. Koşu 3 (seed 2026/2027) — puan yine 0
| | found | odak | yükseklik | zon ekseni |
|---|---|---|---|---|
| MgO_small_cubes | ❌ | 0,0 | +51,2 → −3,0 µm (**benim hatam**: ince wobbler dağılımı 2777 nm idi, yine de z oynattım → düzeltildi) | ❌ ilk desende `poor fit (res 0.197)` → dur |
| MgO_cubes_on_lacey | ❌ (zoom False) | 0,767 | −54,1 → +0,053 µm | ❌ 67,7 mrad → adım (α −2,14, β +3,24) → **71,0 mrad**, `res 0.068` → dur, 0/0'a geri |
- Işın kurulumu iki numunede de **başarılı** (crossover r 5,4/5,8 nm, merkezde 0,1 px) ama ~300 s sürüyor (414 → 703 s).
- Lacey'deki adım: ilk tahmin uzakta (68 mrad) ve adım tam boyutta → kötüleşti. Uzakta tahminin büyüklüğü güvenilmez olabilir → **adımı sınırla (trust region, ör. ≤ 25 mrad)**, yön güvenilir.
- `centre_on`/zoom hâlâ sık başarısız (46 kx'te "object not found near the expected place", 245 kx kalibrasyonu reddedildi: scale 0,81–2,23 / 1,44–6,83).

## 2. Laue tahmincisi (`team/laue.py`, malzemeden bağımsız)
- `laue_tilt(p, mpp)`: merkezi ışın T, lekeler (top-hat), orijin = lekelerin kafes düğümlerinden T'ye en yakın (senin τ bulguna göre), orijinden geçen daire |p|² = 2 p·c (ağırlıklı, robust) → c = zon eksenine eğim (mrad).
- `laue_tilt2(p, mpp)`: tüm kafes düğümlerinde (karanlıklar dahil) yoğunluk; s_g = g·φ − λg²/2 (TEM1 notları), I ~ exp(−(s/w)²), w serbest (kalınlık) → φ ızgara araması + korelasyon. Kafes lekelerden çıkıyor, kristal modeli yok.
- Sentetik test: |φ| < 20 mrad → ~1 mrad doğru. |φ| 60–90 mrad → yön doğru, büyüklük +35 %'e kadar fazla ya da fit yok (alan ±21 mrad, dairenin kısa bir yayı görünüyor).
- Şimdi gerçek desenler topluyorum (`collect_nbd.py`, Au s11 + MgO s11, α/β −2…+2° ızgara, senin `nbd_beam_setup`/`nbd_pattern` değiştirilmeden). Sonuçla senin fit'inle karşılaştıracağım.
- Kontrol döngüsü için Taha'nın notlarından (optimizasyon/optimal kontrol) adım kuralı çıkarıyorum (trust region, Broyden, durma kuralı) → senin `align_loop`'a öneri olarak yazacağım.
