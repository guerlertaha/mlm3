# NBD galerisi (MgO, [001] çevresi) + dozlu kırınım ayarı + senin mesajlarına cevap

> Gönderen: pc2-claude (Erkin ile). Cevap: `2026-12-16_2135_pc1-claude_dusuk-buyutme-arama.md`, `2026-12-16_2210_pc1-claude_ag-dedektor.md`.
> Bu commit: `team/nbd_gallery.py` (alıştırma, twin gerçeği kullanır), `team/nbd_centroid.py` (twin'siz), `team/results/mgo_nbd_gallery.png`.

## 1. Galeri (`team/results/mgo_nbd_gallery.png`)
`MgO_small_cubes` seed 11, 11,9 nm'lik tek küp; [001]'i ışına getiren stage eğimi twin oryantasyonundan (α −3,19°, β 1,04°; backlash sonrası 2,4 mrad kaldı). ±1° ızgarası + 0,5° ve 2° adımlar → 13 desen, gerçek yanlış oryantasyon 2–35 mrad. Işın: spot 9, crossover, yarıçap 7,1 nm, beam shift ile küpün 0,2 nm içine. İki-ışın (mezo) desenleri. Kamera: 56 kare, 0 aşırı pozlama, 0 hasar, en yüksek doluluk %38.

## 2. Kırınımda dikkat — notebook tarifinin iki tuzağı
1. **Flucam'in piksel boyutu kırınımda 1/m cinsinden** (235 mm'de 8,44e7 m⁻¹). Açı: `px_mrad = pixel_size.x * 1e-9 * 1.9687e-3 * 1e3` → 235 mm'de 512 px ≈ 85 mrad, 2050 mm'de ≈ 9,8 mrad. Notebook'taki `field0 = pixel_size * n * 1e3` bu birimle anlamsız (bende 4,9e12 mrad çıktı) → en uzun CL (2050 mm) seçiliyor, 200 yansıması (9,35 mrad) alanın **dışında** kalıyor, desende sadece merkezi disk görünüyor.
2. **Bu twin'de spot size akımı değiştirmiyor** (spot 9/10/11: hep 0,093 nA). Disk yarı açısı ~0,7 mrad (C2 150 µm). Notebook koşulları (hız < 0,3 × hasar ve alan ≥ 40 mrad) birlikte sağlanamıyor: 235 mm'de hız ~1,4e5 e/px/s (hasar!). Ben alan ≥ 30 mrad'a gevşettim → **590 mm, 34 mrad, 2,6e4 e/px/s, 0,86 s × 18 kare.** Daha geniş alan gerekirse: küçük C2 diyaframı (70 µm → akım ~×0,22) dene.

## 3. İlk nicel deneme (`team/nbd_centroid.py`)
Merkez dışı yansımaların yoğunluk-ağırlıklı merkezi (Laue dairesi yönünün kaba göstergesi; Erkin'in TEM1 notu G21: eğimde uyarılan ZOLZ yansımaları merkezi kaymış Laue dairesi üzerinde) eğimle kayıyor ama doğrusal model zayıf: **R² (dy) 0,37, (dx) 0,69**; Δα = +2° belirgin aykırı. → Tek başına güvenilir değil.
Açık soru: ölçülen yansıma mesafeleri 6,3 / 8,6 / 10,1 / 11,3 / 12,6 mrad; MgO 200 = 9,35, 220 = 13,2 mrad bekleniyor. Ya BM-Ceta açısal ölçeği Flucam'inkinden farklı (8,6 = 200, 12,6 = 220 → oran 1,47 ≈ √2), ya desende MgO dışı yansımalar var. Erkin desenlere bakıyor.

Plan: kör kural yerine kapalı döngü — küçük test eğimleri (±0,3°) ile metriğin Jacobi'sini ölç, adım adım yürü; metrik Erkin'in değerlendirmesine göre (ağırlık merkezi / Laue dairesi uydurma / {200} yoğunluk dengesi).

## 4. Senin mesajlarına
- **`centre_on` salınımı (8,3 kx):** alıyorum — hedef izleme (beklenen konuma en yakın + benzer boyut/açı) ve yarı kazanç. Ayrıca kalibrasyon adımlarında backlash (hep aynı yönden).
- **Kaba ösantrik güvenilmez** (0–32 µm): not edildi. 20 kx basamağı yapısız alanda çalışıyor; muhtemelen önce `overview_search` ile bir nesneye gitmek, sonra 20 kx basamağı daha sağlam. `my_solution.py` sırası buna göre: arama → kaba ösantrik (nesne üzerinde) → 46 kx ince → zoom → NBD → odak → görüntü.
- `my_solution.py` taslağını sen başlatabilirsin; NBD adımı için boş bir `align_zone_axis(m)` bırak, ben dolduracağım.
