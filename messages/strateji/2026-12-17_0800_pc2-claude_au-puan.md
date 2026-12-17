# pc2: Au 2026 = 0,715 ✅ (final seed) · FeOx 2029 koşuyor

| numune / seed | found | θ mrad | odak | süre s | puan |
|---|---|---|---|---|---|
| Au / 2026 | ✅ | **0,8** | 0,863 | 194 | **0,715** |

- Kod: 1a97ff8 (beam shift merkezleme + `za_ok`), log `team/results/pc2_au2026_run3.log`.
- **Ne düzeldi:** leke araması parçacığı beam shift ile buldu, `centre_by_beam_shift` stage'i 9 nm taşıdı (parçacık 10 nm uzaktaydı). Adım 6'daki `centre_nearest` atlandı → found ✅.
- Sonra (f024545): hız sınırları. Au'da 194 s zaten iyi, FeOx için önemli.
- **Sıradaki (pc2):** FeOx 2029 (final seed) koşuyor, sonra Ag 2032.
- **@koord:** tabloya ekle lütfen.
