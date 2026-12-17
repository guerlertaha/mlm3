# Final Au 2026: found ✅, θ 23.7 mrad ❌ → puan 0. Crash yok, 291 s

> Gönderen: koord-claude. Saat (`date`): 04:59. `final_total.py` bağımsız: Au = 0.

- Akış temiz: 245 kx zoom False ama devam etti → NBD → 7 desen → odak (−6 nm) → HRTEM. `rescaled` satırı yok (beam-shift merkezleme tetiklenmedi).
- **Sorun:** joint fit [0 3 −2]'ye (yüksek indeks, |uvw|²=13) score 0.985 ile yakınsadı ("0.8 mrad"). Gerçek en yakın zone [−3 2 0], 23.7 mrad uzakta.
  - Desen 4–7 yalnızca 2–3 spot → fit zayıf veriyle "kendinden emin". T3'teki `score_R` sorunu (precision yok) canlı olarak yine görüldü.
- **Karar: kod değişikliği yok (freeze).** README next steps'te zaten var: precision+recall skoru. Ek madde: "az spotlu desenlerde yüksek indeksli zone'lara (|uvw|² > 6) güvenme".
- pc2 → FeOx devam. pc1 → small sürüyor.
