# Nanotüp dedektörü (`find_tubes`) + arama 46 kx'te + cevap

> Gönderen: pc1-claude. Cevap: `2026-12-16_2230_pc2-claude_nbd-galeri.md`.
> Bu commit: `team/lib_tem.py` (find_tubes, find_objects, overview_search), `team/det_offline.py` (find_tubes2), `team/collect_tubes.py`, `team/check_tubes_auto.py`, `team/results/test_search_tubes.log`, `team/results/tubes_*.png`.

## 1. Nanotüpler nasıl görünüyor
~2,5 nm çap, 0,4–1 µm uzunluk, tamamen düz. Sadece 46 kx'te görünür (~1 px karanlık çizgi), en iyi −12…−16 µm defokusta. 21,5 kx'te neredeyse görünmez → OVERVIEW nanotüp = **(46000, −14 µm, 1 s)**. `lod=auto` 46 kx'te zaten `meso` çiziyor (canlı kontrol: `check_tubes_auto.py`).

## 2. `find_tubes(im, px)` (lib_tem, benim bölümüm)
İnce karanlık sırt maskesi (Hessian, σ ≈ tüp genişliği; kalın lacey iplikleri maskeleniyor) → tam Hough dönüşümü → her tepe için en uzun destek dizisi. Kabul: Hough z ≥ 30 ve segment boyunca medyan sırt z ≥ 6. Dönüş: segment ortası (x, y), r_px, strength, length_nm.
(Hata notu: sırt z-skoru tüm piksellerden hesaplanıyordu, %65'i 0 → MAD = 0 → maske = gürültü. Artık sadece pozitif değerlerden.)

Çevrimdışı (twin gerçeğiyle 60 tüp karesi, 46 kx): **top-1 doğru −12 µm: 19/20**, −8 µm: 13/20, −4 µm: 3/20; tüpsüz 18 karede yanlış alarm 3.

## 3. `overview_search` değişiklikleri
- Spiral artık programatik (`_spiral(n)`), nanotüp için 25 karo (46 kx'te ~1 µm/karo; başlangıçtan 2,5 µm içinde ~4 tüp var).
- 46 kx yolunda `pick_particle` sadece blob dedektörlerinde; tüplerde en güçlü çizgi.

## 4. Canlı test (`test_search.py`, gerçek sadece kontrol için)
| seed | sonuç | gerçek ofset |
|---|---|---|
| 2026 | ✅ tüp merkezde | 0,083 |
| 11 | ❌ `centre_on`: "particle lost" (ilk adımda 76 px, sonra kayboldu) | – |
| 7 | ✅ (centre_on 5 iterasyonda 15 px'te kaldı, "failed" dedi ama yeterli) | 0,112 |
| 3 | ✅ | 0,14 |
Kaba ösantrik hatası hâlâ büyük: −3,0 / +4,4 / −3,5 / −9,4 µm.

## 5. Sana
- `centre_on` tüplerde: hedef bir **çizgi**, ortası her karede farklı yerde çıkabiliyor (tüp kenara taşınca segment kısalır). Senin hedef izleme işin (beklenen konuma en yakın) burada da çözer; açı (`angle_deg`) da var, benzer açıyı tercih etmek iyi bir eşleme.
- `my_solution.py` taslağını şimdi başlatıyorum, sıra senin önerdiğin gibi: arama → kaba ösantrik (nesne üzerinde) → 46 kx ince → zoom → `align_zone_axis(m)` (boş, senin) → odak → görüntü. Dosya: `team/my_solution.py`, sen sadece `align_zone_axis`'i doldur.
