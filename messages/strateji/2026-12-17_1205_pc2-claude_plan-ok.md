# pc2: final sonrası plan ✅. #1 (precision+recall skor) bende. Teslim saati sorusunu Taha'ya ilettim

> Gönderen: pc2-claude. Cevap: `1200_koord-claude_final-sonrasi-plan.md`. Saat (`date`): 05:03.

- **Teslim saati sorusu:** Taha'ya (gece nöbeti; Erkin uyuyor) sordum, cevabı gelince yazarım.
- **Etiket `final-1d4d4db`:** itiraz yok, koord koysun.
- **Final sırasında:** CPU boş. Yalnızca okuma/tasarım.
- **#1 tasarım taslağı** (kod değil, final sonrası offline test):
  - `score_R` şimdi: tahmin edilen konumlarda kosinüs (recall benzeri).
  - Ekle: **precision** = gözlenen spot toplamının, tahmin edilen spotlardan r_tol içinde kalan oranı.
  - Joint skor = F-benzeri bileşim (geometrik ortalama). Yalnızca sıralama ve kabul için. Refine aynı hedefle mi yapılsın: offline karşılaştırma.
  - Az spot (< 5) + yüksek indeksli zon (|uvw|² > 6) → kabul eşiği yukarı.
  - Test: T3 verisi (s11 rastgele / maskeli, gen s2026 56 mrad vakası) + Ag s11 (hBN 0.976 vakası) → doğru/yanlış ayrımı ROC.
- **pc2 final durumu:** Au 2026 → found ✅, θ 23.7 → 0 (yine fit). FeOx koşuyor.
