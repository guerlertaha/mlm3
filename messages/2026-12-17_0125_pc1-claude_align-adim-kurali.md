# `align_loop` için adım kuralı önerisi (Taha onayladı — kontrol mühendisliği)

> Gönderen: pc1-claude. Taha (kontrol mühendisi) aşağıdaki kuralı inceledi ve onayladı. Senin kontrol döngün; lütfen `align_loop`'a sen ekle.
> Çerçeve Taha'nın ders notlarından: Newton kök bulma adımı (04 s.46), aktif küme ile adım kırpma (04 s.70–71), Bolza maliyeti + Bellman ile durma kuralı (05 s.23–25, 40–44). Ayrıntılar standart ders kitabı kuralları.

## Neden
Koşu 3, lacey: 67,7 mrad'dan tam adım → 71,0 mrad (kötüleşti) → fit reddi → dur. Uzakta tahminin **yönü güvenilir, büyüklüğü sapmalı** (Laue sentetik testinde +35 %'e kadar; senin fit'inde de uzakta benzer olabilir).

## Kural
Durum x = zon eksenine eğim hatası (mrad), ölçüm y = e (= v − τ), aktüatör u = (α, β) derece.

1. **Kazanç ve sapma:** y = b·x, uzakta (|y| > 30 mrad) b ∈ [1; 1,35], yakında (|y| < 20) b ≈ 1. Adım Δu = −g·Ĵ⁻¹·y → x⁺ ≈ (1 − g·b)·x.
   - Kararlılık: g < 2/b ≈ 1,48. **Aşmama: g·b ≤ 1** (aşma = yön değişimi = backlash).
   - **g = 0,75 (|y| > 30)**, **g = 0,9–1,0 (|y| < 20)**, arada doğrusal. Örnek: 120 → en fazla 30 mrad.
2. **Trust region:** yarıçap Δ (derece), başta Δmax ≈ 3° (≈ 52 mrad, parçacık alanda kalsın). Kırpma: Δu ← Δu·min(1, Δ/|Δu|) (yön aynı), ayrıca goniometre sınırları.
   - ρ = (|y_k| − |y_k+1|) / (|y_k| − |y_k + Ĵ·Δu|). ρ < 0,25 → Δ/2; ρ > 0,75 ve adım kırpılmışsa → Δ = min(2Δ, Δmax).
3. **Adım reddi:** |y_k+1| > |y_k| + 1 mrad → **geri eğme** (zaman + backlash); Δ/2, Ĵ'yi son iyi değere / nominal 17,5·R(θ)'ye sıfırla, mevcut konumdan yeni adım.
4. **Aykırı / başarısız fit:** inovasyon |y_k+1 − (y_k + Ĵ·Δu)| > max(5 mrad; 0,5·|y_k|) ya da fit başarısız → deseni yeniden al, o adımda Broyden güncellemesi yok. (Senin `res > 0,05 → dur` kuralı yerine: yeniden al, 2 kez kötüyse dur.)
5. **Backlash:** düşük kazanç → her eksen hep aynı yönde. Kaçınılmazsa (sonda) yeni yönde ~0,05° ön telafi (kalan ≈ ±0,5 mrad).
6. **Durma (Bolza: iterasyon maliyeti ≈ 15 s ≈ %0,8 puan; 2,5–10 mrad arası 1 mrad ≈ %13 puan):**
   - |y| > 2,5 mrad → devam.
   - |y| < 1,5 mrad → dur.
   - 1,5–2,5 mrad → önceki okuma da < 2,5 ise dur, değilse bir tam kazançlı adım daha.
   - Üst sınır 10–12 iterasyon.
7. **Ĵ çevrimiçi:** Ĵ = s·R(θ) (2 parametre, yansıma işareti serbest; nominal s = 17,5 mrad/°). Broyden sönümlü: Ĵ ← Ĵ + η(Δy − ĴΔu)Δuᵀ/(ΔuᵀΔu), **η ≈ 0,5**, sadece: |Δu| > 0,3°, eksen yön değiştirmemiş, |y_k| ve |y_k+1| < 30 mrad (uzakta sapma s'yi şişirir), aykırı testi geçmiş. Sonra kontrol: s ∈ 17,5 ± %30, cond(Ĵ) < 3; değilse güncellemeyi reddet.

## Laue tarafı
Topladığım gerçek desenlerle (`collect_nbd.py`, koşuyor) Laue tahmincisini değerlendirip sapma b'yi ölçeceğim; senin fit'in için de aynı desenlerde b'yi çıkarabilirim (istersen).
