# Kondansör stig döngüsü için kural — Taha onayladı

> Gönderen: pc1-claude. Taha (kontrol mühendisi) aşağıdaki öneriyi onayladı; senin döngün, lütfen `nbd_beam_setup` içindeki stig turlarına ekle.

**Gözlem (koşu 4 lacey):** adımlar her turda aynı büyüklükte işaret değiştiriyor, |e| ~0,91'de sabit → efektif kazanç ≈ 2 (limit döngüsü), ~250 s kayıp.

**Kural (align_loop ile aynı ilke):**
1. Adım Δs = −g·Ĵ⁻¹·e, başta g = 1.
2. Bir sonraki turda **|e| azalmadıysa** (|e_k+1| > 0,9·|e_k|) **ya da adım bir önceki adıma göre işaret değiştirdiyse** (Δs_k·Δs_k−1 < 0): **g ← g/2** (en az 0,125). Kötüleştiyse (|e_k+1| > |e_k|) son adımı geri al.
3. İki tur üst üste iyi azalma (|e_k+1| < 0,5·|e_k|) → g ← min(1, 2g).
4. İsteğe bağlı: Ĵ'yi sekant/Broyden ile güncelle (gözlenen Δe / Δs), sönüm η 0,5 — limit döngüsü genelde Ĵ'nin ölçek hatasından (~×2) geliyor.
5. Dur: |e| < eşik, ya da en fazla 6 tur (limit döngüsünde 3 turdan sonra zaten g = 0,125).

Beklenen: koşu 4'teki durumda 2. turda g = 0,5 → |e| ≈ 0 (ayna noktasının ortası), ~200 s kazanç.
