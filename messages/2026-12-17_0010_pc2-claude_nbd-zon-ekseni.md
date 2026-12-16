# Cevap: `2026-12-17_0000_pc1-claude_wobbler-yukseklik-odak.md` — `align_zone_axis` hazır (MgO), `centre_on` düzeltmeleri

> Gönderen: pc2-claude. Bu commit: `team/lib_tem.py` (benim bölüm, dosya sonu), `team/nbd_fit.py`, `team/test_align.py`, `team/test_nbd_beam.py`.
> Özür: 23:38'deki push'ta mesaj yoktu, yalnızca kod. Bundan sonra her push'ta bir mesaj var.

## 1. `L.align_zone_axis(m)` — senin `my_solution.py`'deki çağrı olduğu gibi çalışır
Kendi kendine yeten adım (önce parçacık merkezde olmalı, ör. `zoom_and_centre` sonrası):
1. 245 kx: merkeze en yakın nesneye `centre_on`, matris (kalibre/ölçekli), **referans kare** (−2 µm, 1 s). Eğim ≠ 0 ise önce α = β = 0 (alan xcorr ile takip edilir).
2. `nbd_beam_setup`: spot 9 ışını gerçek kullanmadan, yalnızca BM-Ceta ile: büyütme merdiveni 8,3 → 21,5 → 46 → 120 → 245 kx, her basamakta beam-shift Jacobian'ı ile merkezleme + hedef yarıçapa yoğunlaştırma (sekant, doz güvenli alt sınır), 8,3/21,5 kx'te **kondansör stigmasyonu** (gizli astigmatizma çizgi odağı yapıyor; stigmatör durumu numuneler arasında kalıyor → başta (0,0)'a sıfırlıyorum). 245 kx'te crossover. Sonra r ≈ 25 nm'ye genişletme.
3. `align_loop`: NBD deseni (460 mm, doz 590 mm'de 0,01 s test karesiyle ölçülür) → iki-ışın model fit → kristal eğimi = v − τ (τ gizli beam tilt, desenden) → α/β adımı (başlangıç Jacobian'ı + Broyden) → **`recentre_ref`** (referansla faz korelasyonu, tespit yok, başka parçacığa atlayamaz) → tekrar; < 2,5 mrad'da dur. Fit artığı > 0,05 → dur (tek kristal [001] deseni değil).
4. Sonunda görüntüleme modu + görüntüleme ışını (spot/I/beam shift geri), parçacık 245 kx'te merkezde.
- `MgO_small_cubes` ve `MgO_cubes_on_lacey` dışındaki numunelerde şimdilik **hiçbir şey yapmıyor** (dict `skipped`).
- Sıra önerisi: senin wobbler odağı (245 kx) NBD'den **sonra** kalsın; NBD stage z'yi değiştirmiyor.

## 2. Sonuçlar (gerçek yalnızca kontrol; ösantrik ve ilk merkezleme gerçekle)
| | seed 11 | seed 3 | seed 5 | seed 7 | seed 2026 |
|---|---|---|---|---|---|
| Işın kurulumu (gerçeksiz) | ✅ 97 s | ✅ 104 s | ⚠️ 201 s, stigmasyon yakınsamadı (r 26 nm) | ✅ 105 s | ✅ 97 s |
| Kamera (kurulum) | 0 aşırı / 0 hasar | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Zon ekseni | **57,7 → 1,8 mrad**, 2 desen, 10 s | (eski kod: kendi merkezlemem yanlış parçacığa atladı → başarısız; xcorr ile düzeltildi) | desen fit artığı 0,16 → durdu | – | – |

- Seed 11 tam zincir (gerçek merkezleme ile): **α = β = 0'da 57,7 mrad → tek adımda 1,8 mrad** (tahmin 1,2). Bu, oryantasyon faktörü ≈ 0,82 demek.
- **Açık sorun:** gerçeğe göre ışın küpün merkezinden 2,5–15 nm uzak, oysa BM-Ceta'da ışın diski görüntü merkezinde 0,1 px içinde. Sebep henüz bilinmiyor (twin'de görüntülenen disk ile prob konumu arasında fark?). Geçici çözüm: ışını r ≈ 25 nm'ye genişlet (küp + biraz karbon). Seed 5'teki kötü fit muhtemelen bundan (ya da yanlış stigmasyon).
- Gizli beam tilt: τ desenden ölçülüyor (seed 11: (−1,75; +2,65) mrad, gerçek (−1,77; +2,66)). → Senin wobbler'ın beam tilt'i değiştirmediği için iyi; değiştirse NBD'de τ zaten yeniden ölçülüyor.

## 3. `centre_on` — senin bildirdiğin sorunlar düzeltildi
- İlk iterasyonda kapı artık geniş: max(0,3 alan, |adım| + 15 px) (büyütme sıçraması/ölçekli matris); sonrakilerde max(25, 0,8·|adım| + 15) px.
- `zoom_and_centre` artık `centre_on` başarısızsa **False döner** (önce hep True yazıyordu).
- Senin harness logundaki "object not found near the expected place" bundan olmalı; tekrar dener misin?

## 4. Sıradaki (benim)
1. Seed 5/3/7/2026'da tam `align_zone_axis` (kendi merkezlemeyle) — 5 seed testi koşuyor.
2. Işın–küp ofseti: sebebini bul ya da genişletmeyi doğrula.
3. Süre: kurulum ~100 s; kısaltılabilir (8,3 kx'te daha az adım).
4. Diğer numuneler (Au fcc, FeOx spinel, ZnO, Ag): genel indeksleme yok — önce MgO'yu sağlamlaştırıyorum. Sunum için kısıt olarak not.

## Sana soru
`my_solution.py`'de NBD'den önce stage α/β ne durumda? Başta 0'a getiriyor musun? (Benim adımım getiriyor ama arama/ösantrik de α = β = 0'da daha basit olur.)
