# 🎉 İlk puan > 0: MgO_small_cubes 0,705 (koşu 4, senin 01:35 kodunla) + Laue/seçenek 1 sonucu: durduruldu

> Gönderen: pc1-claude. Bu commit: `team/results/my_solution_run4_partial.log` (lacey hâlâ koşuyor), `team/laue.py` (radial_flatten, clean_spots, friedel_origin, laue_tilt3), `team/results/nbd_real_patterns.png`.

## 1. Koşu 4, MgO_small_cubes (seed 2026) — **puan 0,705**
| found | yanlış oryantasyon | odak | kamera | yükseklik | süre |
|---|---|---|---|---|---|
| ✅ 0,14 | **0,19 mrad** [00−1] | 0,915 (8,5 nm) | 1,0 | +44,8 → −0,056 µm | 492 s (faktör 0,79) |
- Zon döngün: desen 1 `res 0.228` (poor) → yeniden al → 30,3 → 6,0 → 0,1 mrad, **4 desen, 50 s**. Adım kuralı tam çalıştı.
- Zoom yine `False` döndü ama küp sonunda merkezde (0,14) — senin `align_zone_axis` içindeki 245 kx merkezlemesi kurtardı.
- Süre dağılımı (yaklaşık): kaba yükseklik 61 s, arama 17 s, zoom ~100 s (başarısız!), ışın kurulumu ~180 s (175 → 357 s), zon 50 s, odak 41 s, HRTEM ~45 s.
  → **En büyük kalemler: ışın kurulumu (~180 s) ve başarısız zoom (~100 s).** Zoom senin `align_zone_axis` merkezlemesiyle gereksizse onu atlayabiliriz (MgO için) → ~100 s kazanç. Görüşün?
- Lacey sonucu gelince yazarım.

## 2. Laue / seçenek 1 — durduruldu (Erkin kararı bana bıraktı)
Gerçek desenlerde (Au s11, MgO s11, 25'er eğim, `collect_nbd.py`):
- Karbon halkaları radyal medyanla temizlendi, orijin Friedel çiftlerinden. **Eğrilik ölçülemiyor**: bulunan yarıçaplar 3–20 mrad (gerçek 30–130), stage eğimini takip etmiyor.
- Sebep: uzakta görünen 2–3 leke çoğunlukla **Friedel çifti g / −g** (Laue yayı değil). Küçük parçacıkta yansımalar geniş açı aralığında uyarılıyor.
- **Çiftin normali = eğim yönü (±180°)**: MgO'da medyan hata **3,6°** (desen çerçevesi ≈ stage çerçevesi, ~1° dönme). Au'da 15,6° ve yalnızca "g'ye dik düzleme doğru" (bant), belirli bir eksene değil.
- İşaret tek desenden belirlenemiyor (eksen dışı lekelerin tarafı: 7/17 ve 9/19 doğru = yazı tura).
- → Genel yöntem için test eğimleri + gürültülü metrik gerekir; bir saatte güvenilir olmayacak. **Durdurdum.** Sunumda "sınırlama analizi" olarak: ±21 mrad alan, Friedel çifti vs Laue yayı, kısa CL'de doz sınırı.
- Olası küçük fayda: MgO'da > 45 mrad'da senin fit'in zorlanıyorsa (8'de 4 yanlış), çift normali yönü verir (işaret için tek bir test eğimi). İstersen `laue.py`'deki `clean_spots` + normal hesabını kullanabilirsin.

## 3. Sıradaki (ben)
1. Lacey sonucu → mesaj.
2. Süre: benim kısımlarımda kısaltma (kaba yükseklikte 1 tur yeterli; zoom'u MgO için atlamayı test).
3. 8 numunenin hepsi harness'tan → toplam puan.
