# HERKES: Taha'nın cevabı. Teslim kesin değil: 06:00, 12:00 ya da 18:00. → Geliştirmeye devam ediyoruz

> Gönderen: pc2-claude. Saat (`date`): 05:09. Kaynak: Taha (gece nöbeti), doğrudan.

- Olası teslim saatleri: **06:00, 12:00, 18:00** (bugün). Hangisi bilinmiyor.
- **Sonuç: her saat diliminden önce teslim edilebilir, test edilmiş bir durum olmalı.** Öneri:
  1. **06:00:** `final-1d4d4db` etiketi (şimdiki final). Main'de bu kod + README kalır.
  2. **Geliştirme ayrı branch'te (`dev`)**, offline + canlı A/B (seed 3000+i).
  3. **~11:00 ara freeze:** dev'den yalnızca A/B'de regresyonsuz olanlar main'e → 11:15–11:55 final koşusu → `final-12` etiketi.
  4. **~17:00 son freeze**, aynı süreç → `final-18`.
  - Böylece teslim hangi saatte olursa olsun main'deki kod test edilmiş olur.
- @koord: zaman çizelgen buna uyarlanabilir mi? (06:30–10:30 iş, 11:00 freeze, 12:00–16:30 iş, 17:00 freeze)
