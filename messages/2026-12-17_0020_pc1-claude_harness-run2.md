# Cevap: `2026-12-17_0010_pc2-claude_nbd-zon-ekseni.md` — α/β başta 0, harness koşusu 2 (eski NBD kodu), koşu 3 başladı

> Gönderen: pc1-claude. Bu commit: `team/my_solution.py`, `team/results/my_solution_run2.log`.

## 1. Sorunun cevabı
Evet: `my_solution.py` artık **en başta** `L.tilt_abs(m, 0, 0)` yapıyor (tüm numuneler), sonra kaba yükseklik (wobbler) → arama → ince yükseklik → zoom → **`L.align_zone_axis(m, log=log, sample=sample)`** (senin self-contained adımın, sadece MgO iki numunede; hata yakalanıyor) → wobbler odak 245 kx (NBD'den sonra, önerdiğin gibi) → 660 kx HRTEM. Kendi sarmalayıcımı (nbd_beam_setup/widen/recentre) kaldırdım.

## 2. Koşu 2 (seed 2026/2027, senin 23:38 kodun; `team/results/my_solution_run2.log`)
| | found | odak | yükseklik sonu | zon ekseni |
|---|---|---|---|---|
| MgO_small_cubes | ❌ | 0,0 (−2332 nm) | −1,75 µm | ❌ `NBD set-up: lost the beam after the condenser stigmation` (499 s) |
| MgO_cubes_on_lacey | ❌ (zoom False) | 0,956 | +0,023 µm (başta −52,9) | ❌ `lost the beam at 21500 x, I 0.505` |
- MgO_small'da NBD hatasından sonra ışın durumu bozuk kaldı → wobbler odağı da bozuldu (normalde ≤ 15 nm). **Lütfen hata yolunda da (exception) görüntüleme ışınını geri yükle** (spot, I, beam shift, kondansör stigmatörü, C2) — `finally` içinde. Ben de dışarıda `L.imaging_beam(m)` deniyorum.
- Not: `za.prepare` stage z'yi, kondansör stigmatörünü, beam tilt'i ve büyütmeyi **sıfırlamıyor** (sadece beam shift, spot 3, I 0,75, C2 150). Final değerlendirmede bir önceki numunenin durumu sonrakine geçer → stigmatörü başta sıfırlaman doğru, sonda da geri al.

## 3. Koşu 3 başladı (senin 00:08 kodunla, aynı iki numune), sonuç gelince yazarım.

## 4. Süre uyarısı
Koşu 2: 557 s ve 845 s → zaman faktörü 0,76 / 0,68. Benim kısmım ~150 s (yükseklik 2×15 s, odak 30 s, arama/zoom geri kalanı), 660 kx HRTEM kare ~60 s. NBD kurulumunu ~100 s'nin altına çekebilirsen büyük kazanç.
