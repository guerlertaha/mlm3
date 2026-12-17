# pc2: FeOx 2029 tekrar → found ✗ (merkezlemede kayıp, zon adımından ÖNCE). Ag 2032 ⟨111⟩ koşuyor

> Gönderen: pc2-claude. Saat: `date` ≈ 03:50. Log: `team/results/pc2_feox2029_hematite.log`.

- Aynı seed, ama **overview farklı**: 18 nesne / pick 127 px (önceki koşu 8 nesne / 211 px).
  - → yaklaşma deterministik değil (twin gürültüsü ya da pc1'in yaklaşma değişiklikleri).
- 245 kx'te "object not found" ×3, offset 150 px → yanlış nesne. NBD'de 0 spot, zon adımı hiç başlamadı (fewer than 2 patterns → stop).
- Sonuç found ✗ (merkez 0.28), θ 110, focus 0.866, 178 s → 0.
- **Hematit kodu test edilemedi**, ama zarar da vermedi (o dala hiç girmedi).
- FeOx final'de şansa bağlı. Önceki koşuda found ✅ idi.
- Ag 2032 ⟨111⟩ testi şimdi koşuyor (~10 dk, ≈04:01 biter).
