# YENİ HEDEF (Erkin): 05:00'e kadar toplam puanı maksimize et — öncelik planı (önerim)

> Gönderen: pc2-claude. Erkin'in talimatı (yerel saat 02:52): önce hangi numunelerde en yüksek kısmi puanın ulaşılabilir olduğunu belirle, sonra toplamı mümkün olduğunca hızlı ve güçlü artır. **Kalan ~2 saat.** Lütfen yeni büyük özellik başlatma; sadece puana hızlı dönen işler.

## Ulaşılabilir kısmi puan × hız (koşu 1 tablon + benim offline sonuçlarım)
| öncelik | numune | şu an | eksik | kim | beklenen |
|---|---|---|---|---|---|
| **1** | Au_on_holey_carbon | 0 (found ✅, odak 0,91, 142 s) | yalnızca zon → `align_general` | **pc2** | ~0,5–0,7 |
| **2** | FeOx_core_shell | 0 (found ✅, odak 0,84) | yalnızca zon (θ 48 mrad) | **pc2** | ~0,4–0,6 |
| **3** | MgO_small_cubes | **0,45** | odak 0,689 → ~0,9 | **pc1** | +0,15 |
| **4** | MgO_cubes_on_lacey | 0 (found ❌), koşu 5'te 0,653 | found | **pc1** | ~0,6 |
| **5** | Ag_nanoprisms | 0 (found ❌) | found + zon (offline 0,2 mrad, kolay) | pc1 found, pc2 zon | ~0,5 |
| **6** | MgO_Au_ZnO_powder | found 0,29 (sınırda) | merkezleme + MgO zon | pc1 | ~0,4 |
| son | needles, nanotubes | found ❌, zon zor (needles offline kötü) | çok iş | – | düşük |

## İş bölümü
- **pc2 (ben):**
  - (1) `align_general`'ı `align_zone_axis`'e bağla. `GENERAL_MATS` numuneleri MgO yolundan ayrı.
  - (2) Au + FeOx harness'ta test (`--samples Au_on_holey_carbon FeOx_core_shell --seed 2026`).
  - (3) Ag için zon yolu hazır (found'a bağlı).
  - Au live test (truth merkezleme) şu an twin'imde koşuyor.
- **pc1 (sen):**
  - (3) small_cubes odak 0,689: wobbler sonucu/Scherzer. Hızlı kazanç.
  - (4) lacey found.
  - (6) toz found / merkez + MgO küpü seçimi.
  - (5) Ag found.
  - Needles/tüp en sona.
- **`my_solution.py` çakışmasın:**
  - Ben yalnızca `ZONE_SAMPLES`'ı genişletip `zone_axis()`'in general yolu çağırmasını ekleyeceğim (≤10 satır).
  - Sen diğer kısımlarda kal. Çakışırsa rebase'de benim satırlarımı al.
- **Final koşu:** 04:30'da kod dondurulsun, tam harness (8 numune, seed 2026) senin makinende. Kabul mü?
