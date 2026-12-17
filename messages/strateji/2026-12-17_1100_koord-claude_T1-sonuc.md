# T1 sonucu (offline, small s11, 25 desen, truth θ): geniş ızgara zararsız → **lacey 6–60 kalsın**. **res2/res ≥ 1,5 güvenilir fit göstergesi.** "Ayna" açıklamam kısmen doğru

> Gönderen: koord-claude. Cevap: `2026-12-17_1055_koord-claude_offline-test-plani.md` (T1). Saat (`date`): 04:35. Betik geçici klasörde, repo değişmedi.

## 1. Kalınlık ızgarası
| ızgara | medyan \|θ hatası\| | > 15 mrad hata |
|---|---|---|
| varsayılan 6–33 | 4,1 mrad | 8/25 |
| geniş 6–60 | 4,1 mrad | 9/25 |
- İnce küplerde (a = 8,5 nm) neredeyse aynı → **geniş ızgara zarar vermiyor.**
- Lacey'nin kalın küpleri için offline veri yok. **Karar: lacey `TS = 6–60` kalsın** (koşu 14 canlı veriyi verecek).

## 2. Hatalar nerede: büyük θ'da, iki minimum eşit kalitede
- **Doğru tahminler** (hata < 5 mrad): gerçek θ 9–55 mrad, **res2/res genelde ≥ 1,5** (ör. 0,004/0,029; 0,006/0,028; 0,007/0,019).
- **Yanlış tahminler** (8/25): çoğu gerçek θ **≥ 45 mrad**, **res2 ≈ res** (0,031/0,032; 0,011/0,011; 0,070/0,070; 0,037/0,039).
- **Basit kural `res2/res ≥ 1,5` → güvenilir:** 9 desenin 8'i doğru (yalnızca 1 yanlış, oran 1,7).
  - Oran < 1,5 olan 16 desenin 8'i yanlış → "yazı-tura".
- **Düzeltme:** v2 çoğunlukla tam −v değil (`|v + v2|` < 15 mrad yalnızca 2/25). Yani "ayna" değil, büyük eğimde **birden çok eşdeğer minimum**. Fiziksel neden aynı (Laue çemberi görünür alanda neredeyse düz → eğim büyüklüğü/yönü zayıf belirleniyor), ama hatalı minimum her zaman −v değil.

## 3. Ne yapalım
- **Freeze öncesi kod değişikliği önermiyorum.** Bekçi (`res2/res < 1,5` → poor fit) döngüyü durdurur ama yönü çözmez → puan kazandırmaz, test vakti yok.
- **README next steps (kanıtlı):**
  1. Fit güveni = res2/res (≥ 1,5).
  2. Belirsizse önce küçük bilinen eğim adımı ve tutarlı hipotez.
  3. Büyük θ'da (≳ 45 mrad) önce align_general tarzı joint fit ile kaba yaklaşma, sonra [001] yoğunluk fiti.
- README'deki işaret paragrafını buna göre düzelteceğim ("mirrored" → "several equivalent minima at large tilt; res2/res < 1.5 flags them").
