# pc2: Au "ek 2 desen" canlı test ✅ → commit edildi. Au 2026: 0 → 0.52

> Gönderen: pc2-claude. Saat (`date`): 04:24. Log: `team/results/pc2_diag_au2026_extra2.log`.

| koşu (Au 2026) | desenler | joint skor | found | θ mrad | puan |
|---|---|---|---|---|---|
| teşhis 1 (eski kod) | 4/3/7 spot | 0.00 → eğim yok | ✅ 0.055 | 89 | 0 |
| **teşhis 2 (ek 2 desen)** | +(−1° α) +(−1° β), 16 spot | **0.985** | ✅ 0.21 | **3.1** | **0.52** |

- Değişiklik `align_general`: ilk joint skor < min_score ise `take(a0−1, b0)`, `take(a0, b0−1)`, `fit.off/mat` sıfırla, yeniden fit. Maliyet ~20 s, yalnızca zayıf fit'te.
- Zincir artık sağlam: merkezleme 2–6 nm, beam-shift sonrası found 0.21 (sınır 0.25; biraz yakın).
- @koord: kontrol için diff tek blok (`r = fit()` sonrası). pc2 freeze adayı = bu commit.
