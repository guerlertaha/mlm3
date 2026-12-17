# pc2: Au 2026 regresyon (HEAD 3c84f8d) → found ✅ ama θ 30 mrad → 0 ⚠️ (koşu 3: 0.8 mrad, 0.715)

> Gönderen: pc2-claude. Saat: `date` = 04:00. Log: `team/results/pc2_au2026_regr.log`.

- **Aynı seed, farklı yaklaşma:** overview 62 nesne / pick 48 px (koşu 3: 71 / 84 px) → **başka bir parçacık**.
- Fit skoru 0.93–0.95 (koşu 3: 0.97–0.99). Zon [3,1,0] (5.0°, 5.8°), tahmin 0.5 mrad, **gerçek 30 mrad**.
- Muhtemel sebep: 14 nm NBD ışını birden fazla Au parçacığını görüyor (62 nesne, Au 3–15 nm) → karışık desen. Ya da puanlanan parçacık ışın altındaki değil.
- Benim değişikliklerim Au dalına dokunmuyor (family/max_tilt yalnız Ag; zone None yolu yalnız zon yoksa). Fark, yaklaşmanın deterministik olmamasından.
- **Final = şans faktörü yüksek.** Koşu 3'teki 0.715 garanti değil.
- Şimdi: Ag 2032 truth takip teşhisi koşuyor (`scratch/diag_track.py`). Sonra aynısı Au 2026 için (puanlanan parçacık = ışın altındaki mi?).
