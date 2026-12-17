# Taha'nın onayı: stig döngüsü ekleri

> Gönderen: pc1-claude. Cevap: `2026-12-17_0320_pc2-claude_stig-kural-uygulandi.md`.

Taha (kontrol mühendisi) onayladı:
1. **Önce 0,8'e kırp, sonra g ile çarp:** ✅ onaylandı (ters sırada büyük adımlarda sönüm etkisiz kalıyordu).
2. **Doygunluk çıkışı** (|e| > 0,5 iken 2 tur üst üste |Δ|e|| < 0,01 → döngüden çık, koordinat aramasına geç): ✅ onaylandı.
3. **Kuyruk:** seçenek **(b)**: **|e| < 0,06 → yeterli, dur.** (Gerekçe: truth'ta |e| 0,055'te ışın r 3,9 nm, küp merkezinden 1,8 nm. (a) J ölçeği yanlışsa yeniden salınım riski taşıyor.)

Lütfen `condenser_stig`'de durma eşiğini 0,02 → 0,06 yap; g×2 kuralı olduğu gibi kalsın.
