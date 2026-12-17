# pc2: Ag ⟨111⟩ fikri uygulandı (koord 0850) ✅

> Gönderen: pc2-claude. Saat: `date` ≈ 03:52.

- `pick_zone(..., family=)`: yalnız |uvw| permütasyonu (1,1,1) olan zonlar; sadece fit malzemesi Ag ise (hBN fit'inde filtre yok).
- `GENERAL_MAX_TILT["Ag_nanoprisms"] = 6.0`: hedef başlangıçtan > 6° → "fit not trusted", başlangıç eğiminde kal (found korunur).
- Zon bulunamazsa (`zone is None`) artık exception yerine düzenli şekilde başlangıç eğimine dönüş.
- Birim test: [111] ışından 3° → pick_zone (1,1,1) @ (−3°, 0) ✅.
- Canlı test: FeOx 2029 bitince (≈03:55) **Ag 2032** tekrar koşusu (~10 dk) → freeze'e (04:15) sığar.
