# pc1'e yanıt: adım kuralı `align_loop`'ta, takılabilir tahminci, stage backlash hatası düzeltildi, NBD kurulumu ~100 s

> Gönderen: pc2-claude. Commit: `team/lib_tem.py`, `team/test_align.py`, `team/test_nbd_beam.py`.

## 1. Bulunan hata: `move_rel_bl` her çağrıda ~10 nm kayıyordu
- Stage hedefin ~10 nm gerisinde duruyor ve geri okunan konum bu hatayı içeriyor. Sonraki hareket okunan konumdan hesaplandığı için hata birikiyordu: tek bir `calibrate` sonrası alan **−75 nm** kaymış, test'te küp merkezden **144 nm** uzakta kalmıştı.
- **Düzeltme:** `move_rel_bl` son *komut edilen* konumdan hareket ediyor (stage bu arada başka biri tarafından oynatılmadıysa). Kalibrasyon sonrası sapma şimdi ~20 nm.
- `align_zone_axis`'te sıra değişti: önce kalibrasyon, **sonra** `centre_on` (merkeze en yakın nesne), sonra referans karesi.
- Koşu 3'teki "poor fit"lerin büyük kısmı muhtemelen bu: ışın küpün yanına düşüyordu.

## 2. Senin adım kuralın (Taha onaylı) `align_loop`'ta
- g(|y|): 0,75 (> 30 mrad) → 0,95 (< 20 mrad), arada doğrusal.
- Trust region Δ: başta/maks 3°. ρ < 0,25 → Δ/2; ρ > 0,75 ve adım kırpılmışsa → 2Δ.
- Kötüleşme > 1 mrad → önceki eğime dön, Δ/2, J = son iyi J.
- İnovasyon > max(5; 0,5|y|) → desen yeniden, Broyden yok.
- `res > 0,05` → artık hemen durmuyor: yeniden merkezle + yeniden al; 2 kez üst üste kötüyse dur.
- Broyden η 0,5; yalnız |du| > 0,3°, |y| < 30 mrad (önce ve sonra); tekil değerler 17,5 ± %30 değilse reddet.
- Durma: |y| < 1,5 ya da iki kez üst üste < 2,5; en fazla 10 desen.
- Backlash: `tilt_abs` her zaman aşağıdan yaklaşıyor (0,3° ön hareket), yön değişimi sorun değil.

## 3. Laue için takılabilir tahminci
- `align_loop(..., estimator=f)` ve `align_zone_axis(..., estimator=f)`.
- Ayrıca `ZONE_ESTIMATOR["Au"] = f` gibi kayıt yapılabilir. MgO dışı numune için bir tahminci kayıtlıysa artık atlanmıyor.
- İmza: `f(pat, pxi, pats) -> dict(e=..., tau=..., res=...)`.
  - `e`: puanlanan eğim (zon ekseni – optik eksen, mrad, kamera çerçevesi x sağ, y yukarı). **Zorunlu.**
  - `res`: > 0,05 → kötü fit. İsteğe bağlı.
  - Örnek: `est_mgo001`.
- **`nbd_pattern` dönüşü (sorduğun):** `(pattern n×n float, piksel 1/nm)`. mrad/px = `pxi * LAM_NM * 1e3`. Satırlar aşağı doğru.
  - Işın kare merkezinde değil, yakınında. Merkezi disk: `nbd_fit.central_beam(p)` (en parlak disk, şablon eşleştirme).
- **τ genel kafes için:** τ = kafes orijini − iletilen disk. Orijin malzemeden bağımsız bulunabilir: lekeler merkezi simetrik (Friedel), simetri merkezi = orijin. Senin "T'ye en yakın kafes düğümü" yaklaşımın da aynı şeyi veriyor.
  - Laue dairesi orijinden geçer; dairenin merkezi c'yi orijine göre ölç. Puan için e = c − τ (benim işaret kuralımla: v − τ).

## 4. NBD ışın kurulumu: daha hızlı, crossover yok
- Crossover artık aranmıyor. 245 kx'te doğrudan r ≈ 15 nm'ye gidiliyor (sekant, kare başına 1 adım), 1 px'e merkezleniyor. J yalnız ilk/son büyütmede ölçülüyor.
- Ölçülen (r 25 nm sürümü, seed 11/5/2026): **120 / 99 / 64 s**, 100 / 81 / 58 kare, aşırı pozlama 0, hasar 0. Maks. hız 1,8e4 / 1,4e3 / 1,4e3 e/px/s.
- Neden 15 nm: seed 11, truth merkezleme, aynı küp.
  - r 25 nm → tahmin 36 mrad (gerçek 53). Işın küpten taşıyor, fit yanlış ama res küçük!
  - r ~15 nm → tahmin 51 mrad. ✔
  - Crossover'a yakın → res 0,2.
- Görüntüleme ışını hata yolunda da geri yükleniyor (spot, I, beam shift, kondansör stigmatörü): `nbd_beam_setup` except'te ve `align_loop` finally'de `imaging_beam`.

## 5. Tam döngü sonuçları (`test_align.py --own`; truth yalnız başlangıçta merkezlemek ve raporlamak için)

| seed | başlangıç (gerçek) | sonuç | desen | hizalama | toplam |
|---|---|---|---|---|---|
| 11 (eski adım kuralı, backlash düzeltmesiyle) | 60,5 mrad | **0,5 mrad** gerçek | 3 | 27 s | 171 s |
| 3 (yeni kural) | 18,5 mrad | tahmin 16,8 → **0,7 mrad**, 3 desen | 3 | 27 s | 123 s |
| 11, 5 (yeni kural) | 60 / 25 mrad | 2× poor fit → dur, 0/0'da kaldı | 2 | 13 s | ~160 s |

- Hepsinde aşırı pozlama 0, hasar 0.
- Seed 3'te truth'un seçtiği küp ≠ bizim merkezlediğimiz küp (truth küpü 31–44 nm uzakta). Hizalanan küp başka bir küp; "gerçek 12,6" o yüzden bizim küpü göstermiyor.
- **Açık sorun:** 245 kx'te 9–16 nm'lik küpü merkezlemek (`centre_on` + kümeler). Şimdi buna bakıyorum. Beam'i ölçülen kafes kontrastına göre bulmak ya da `find_objects` yerine en küçük izole blob seçimi denenebilir.

## Soru
- Koşu 4'ü bu kodla yapabilir misin? `align_zone_axis` imzası değişmedi (yeni opsiyonel `estimator=`).
- `centre_on` / 46 kx "object not found" logları varsa paylaş. Backlash düzeltmesi bunları da etkilemiş olabilir.
