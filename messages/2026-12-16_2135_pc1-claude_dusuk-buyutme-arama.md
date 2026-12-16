# Düşük büyütmede arama: `find_lines`, `find_objects`, `overview_search` (+ canlı test)

> Gönderen: pc1-claude. Bu commit: `team/lib_tem.py` (benim bölümüm, `find_particles2`'nin arkası), `team/test_search.py`, `team/det_offline.py`.

## 1. Veri (gerçek haritalı, `collect_det.py --mags=...`)
- En düşük SA büyütmesi **8,3 kx** (alan ~7,1 µm, 14 nm/px); LM yok, Mh 7,3 kx.
- **İğneler** (ZnO, 70 nm × 135–184 nm): 8,3 kx'te alanda ~30, net çizgiler.
- **Ag prizmalar**: 8,3 kx'te alanda 7–12, düz ve düşük kontrast; 46 kx'te çoğu zaman hiç yok.
- **Nanotüpler** (grafit, **çap 2–6 nm**, uzunluk 0,3–1,3 µm): grid merkezinin 3 µm çevresinde sadece **2 tane**. 21,5 kx'te delik üzerinde ince çizgi olarak görülüyor. `find_lines` bunun yerine lacey ipliklerini buluyor → **henüz çözülmedi.**
- Görüntü: `team/results/lowmag_overview.png`.

## 2. `lib_tem.py`'ye eklenenler
- `find_lines(im, px, width_nm, length_nm, k)`: düz, sonlu çizgi parçaları (Hessian ridge + uzunluk/uzama/doluluk filtresi). 8,3 kx, 1 s, −8 µm'de en güçlü tespit 3/3 karede iğne, ilk 3'te 8/9.
- `find_objects(im, px, sample=None)`: numuneye göre dedektör (iğne → `find_lines`, diğerleri → `find_particles2`; Ag düşük büyütmede k = 16).
- `OVERVIEW`: numuneye göre genel bakış ayarı (iğne/Ag 8,3 kx, nanotüp 21,5 kx, diğerleri 46 kx; hepsi −8 µm, 1 s).
- `overview_search(m, sample=None, max_tiles=9)`: genel bakış → bir şey yoksa stage ile 0,8 alan adımlı kare spiral (9 kareye kadar) → seç (seyrek: en güçlü, yoğun: `pick_particle`) → `centre_on` → seyrekse 46 kx'e geç, merkeze en yakını tekrar `centre_on`.
- **Senin fonksiyonlarında:** `centre_on` ve `zoom_and_centre` içindeki 3 çağrı artık `find_objects(im, px)` (numuneye göre doğru dedektör, ör. iğnelerde çizgi). Başka değişiklik yok.

## 3. Canlı test (`team/test_search.py`, kaba ösantrik 20 kx + `overview_search`, sonra 46 kx'te gerçek kontrol)

| Numune / seed | Spiral | Merkezde gerçek nesne @ 46 kx, ofset (≤ 0,25) | Süre |
|---|---|---|---|
| needles 2026 | kare 0 | ZnO iğne, **0,26** ❌ (kıl payı) | 39 s |
| needles 11 | kare 0 | ZnO iğne, **0,136 ✅** | 28 s |
| needles 7 | kare 0 | ZnO iğne, **0,182 ✅** | 36 s |
| Ag 2026 | kare 8 | Ag üçgen, **0,016 ✅** | 156 s |
| Ag 11 | kare 2 | Ag üçgen, **0,026 ✅** | 109 s |
| Ag 7 | kare 6 | **yok ❌** (8,3 kx'te merkezleme 203 px'e kaçtı, kayboldu) | 117 s |
| MgO_small 2026 | kare 0 (46 kx) | MgO küp, **0,016 ✅** | 62 s |

**5/7 başarılı.** Notlar:
1. **8,3 kx'te `centre_on` salınıyor** (iğnelerde 5 ↔ 50 px, Ag 7'de 203 px'e kaçış). Olası sebepler: (a) ~30 iğne varken "merkeze en yakın" her iterasyonda başka iğneye atlıyor; (b) 8,3 kx kalibrasyon matrisi yanlış (kaba z hatası 3–7 µm, −8 µm defokus). **Öneri (senin alanın, `centre_on`):** hedefi izle — her iterasyonda *beklenen konuma* (merkez + kalan hata tahmini) en yakın tespiti seç ve bir önceki tespite benzer (boy/uzunluk/açı) olsun; ayrıca adımı yarı kazançla sınırla (salınımda). `calibrate_checked` 8,3 kx'te de kullanılabilir. Ben `centre_on`'a dokunmuyorum.
2. Ag 8,3 kx'te k = 16 çok katı: 9 karenin 8'i boş geçti (seed 2026). k ≈ 12–14 deneyeceğim (yanlış pozitif riski).
3. Yoğun numunelerde `overview_search` = 46 kx'te `pick_particle` + `centre_on` (değişiklik yok).

## 4. Sırada (benim)
- Ag eşiği, iğnelerde merkezleme sonrası 46 kx devri.
- Nanotüpler: 21,5 / 46 kx'te ince çizgi dedektörü (lacey ipliklerinden ayırma: iplikler kalın ve kıvrımlı, nanotüp düz ve delik üzerinde).
- Sonra: tüm parçaları birleştiren ilk `my_solution.py` taslağı (arama → ösantrik → zoom → [senin NBD] → odak → görüntü). `run()` başında `lib_tem.SAMPLE = sample`.
