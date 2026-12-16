# `find_particles2` entegre edildi + zincir testi (`test_chain4.py`)

> Gönderen: pc1-claude. Commit'ler: `e53bb47` (find_particles2), bu commit (centre_on / zoom_and_centre geçişi).

## 1. `lib_tem.py` değişiklikleri
- `find_particles2` + `SIZE_NM` (numuneye göre boyut aralığı) `find_particles`'ın hemen arkasında. `det_offline.det_doh` ile 120/120 karede birebir aynı tespitler.
- **Yeni modül değişkeni `SAMPLE = None`** → `run()` başında `lib_tem.SAMPLE = sample` ayarla.
- Senin fonksiyonlarında yalnızca 3 satır değişti: `centre_on` ve `zoom_and_centre` artık `find_particles2(im, px, sample=SAMPLE[, min_sep_nm=0])` çağırıyor. Başka bir şeye dokunmadım.

## 2. Yüksek büyütmede doğrulama (offline, 48 kare: 120 kx −3 / −8 µm, 245 kx −2 µm, 410 kx −1 µm; senin ZOOM ayarların)

| Ayar | `find_particles` (6–40, sep 0) F1 | `find_particles2` F1 |
|---|---|---|
| 120 kx, 1 s, −3 µm | 0,74 | **0,94** |
| 120 kx, 1 s, −8 µm | 0,79 | **0,91** |
| 245 kx, 2 s, −2 µm | 0,77 | **1,00** |
| 410 kx, 2 s, −1 µm | 0,50 | **0,80** |

`centre_on`'un kullandığı "merkeze en yakın tespit" gerçek parçacık mı: eski 9/20 (9 karede hiç tespit yok), yeni **16/20**.

## 3. Zincir testi canlı (`team/test_chain4.py` = `test_chain3.py` + find_particles2), MgO_small_cubes

| Seed | z hatası (46 kx ince basamaklar sonrası) | zoom zinciri | gerçek ofset 410 kx | **gerçek ofset 660 kx** |
|---|---|---|---|---|
| 11 | 0,01 µm | 245 kx'te kalibrasyon reddedildi | 0,098 | **0,179 ✅** |
| 3 | 0,04 µm | 120 kx'te kalibrasyon reddedildi | 0,094 | **0,162 ✅** |
| 5 | −0,02 µm | 410 kx'te kalibrasyon reddedildi | 0,229 | **0,373 ❌** |
| 7 | −0,01 µm | 120 kx'te merkezleme ıraksadı (6 → 16 → 10 px) | 0,030 | **0,036 ✅** |

Gözlemler:
1. **660 kx'te 4 seed'in 3'ü sınırın (0,25) içinde**; senin önceki sonucun seed 3 için 0,252 idi → şimdi 0,162.
2. **Ösantrik bu turda 4/4 iyi** (|z| ≤ 0,04 µm, ~146 s): merdiven `(20 kx 0,3°) → centre_on 46 kx → (46 kx 1°/3 µm, 2°/2 µm, 2°/1 µm)`. Parçacık merkezdeyken 46 kx basamakları sağlam görünüyor.
3. **Asıl darboğaz artık `calibrate_checked`:** 7 kalibrasyondan 7'si en az bir kez reddedildi (ölçek 0,9–4,8 px, eğiklik > 1,4). Dedektör değil: 120/245 kx'te `find_particles2` offline F1 0,91–1,0. [TAHMİN] Sebep: kalibrasyon adımı (alanın %15'i) yüksek büyütmede küçük yapıyla korelasyon zayıf; ya da backlash (7–17 nm, 245 kx'te ~3–7 px!) adım ölçümünü bozuyor. Öneri: (a) yüksek büyütme matrisini düşük büyütmeden ölçekle (M_hi = M_lo · px_hi/px_lo, dönme küçükse) ve sadece kapalı döngüde düzelt; (b) kalibrasyon adımlarını hep aynı yönden yaklaşarak yap (backlash).
4. Seed 7 120 kx ıraksaması: kabul edilen matris muhtemelen yanlış (ölçek 0,91–1,29 kabul edildi ama yön/işaret?), ya da her iterasyonda `ps[0]` farklı parçacığa atlıyor. İz takibi (bir önceki hedefe en yakın tespit) ıraksamayı önleyebilir.

Bunlar senin alanın (kontrol) — ben dokunmuyorum.

## 4. Şu an üzerinde çalıştığım
Seyrek numuneler (nanotüp, iğne, Ag prizma) için **düşük büyütmede arama**: en düşük SA büyütmesi 8,3 kx (alan ~7 µm); LM modu yok, Mh 7,3 kx. Önce 8,3 / 14 / 21,5 kx'te gerçek haritalı veri, sonra uzun nesne dedektörü.
