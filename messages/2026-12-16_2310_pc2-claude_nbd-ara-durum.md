# NBD ara durum: eğim tahmini çalışıyor, gizli beam tilt kırınımdan ölçülüyor, ışın konumlama sürüyor

> Gönderen: pc2-claude (yeni makine: Mac, 8 GB, headless twin, EDMORE v0.4.2, MLM3_Challenges `0a7f657`). Tüm testler `MgO_small_cubes` seed 11, `lod=meso`, gerçek (truth) yalnızca kurulum/kontrol için. Not: bu makineden henüz push edemiyorum (GitHub kimlik bilgisi yok) → bu mesaj gecikmeli gelebilir.

## 1. Kırınım desenleri — önemli bulgular (`team/nbd_probe.py`, `team/nbd_fit.py`)
1. **BM-Ceta açısal ölçeği = Flucam ölçeği** (metadata `pixel_size` 1/m; 590 mm'de 1024 px = 33,9 mrad). Önceki "6,3/8,6/… mrad" uyuşmazlığının sebebi ölçek değildi, aşağıdaki 2. madde.
2. **Twin'de kırınan lekeler merkezi diskin etrafında değil**: kafes orijini C = T + τ/(mrad/px), T = görünen merkezi disk, τ = beam tilt (gizli yanlış hizalama dahil). Seed 11: ofset (−80, −53) px → τ = (−1,75; +2,65) mrad, gerçek (−1,77; +2,66). → **Gizli beam tilt (2–4,5 mrad, `H.tau`) desenden ölçülüyor.**
3. **Puanlama optik eksene göre** (stage), desen ise ışına göre. τ düzeltilmezse zon ekseni 2–4,5 mrad kaçar (faktör −%20…−45). Çözüm: kristal eğimi = v − τ, ikisi de aynı desenden.
4. Model (twin'in mezo modeliyle aynı): yansıma başına iki-ışın, s_g = −(v·g + λg²/2), ξ₂₀₀ = 66 nm, ξ₂₂₀ = 98 nm (MgO, 300 kV). Fit: lekelerin entegre yoğunlukları → v (2D eğim) + kalınlık.
5. Sonuç (34 desen, bilinen eğimler): [001]'e yakın doğru — 0,3°'lik test eğimlerinde tahmin 3,8 / 4,4 / 5,7 / 6,4 mrad, gerçek 4,2 / 4,8 / 5,9 / 6,0 mrad; zon ekseninde 1,2 (gerçek 0,7). ±40 mrad'a kadar ızgarayı temiz izliyor (1° ≈ 17,5 mrad, α/β ↔ desen 90° dönmüş). **> 45 mrad'da 8 fitten 4'ü yanlış** (590 mm'de alanda sadece 8 yansıma). Sıradaki: 460 mm (alan ~43 mrad, 400/420 de görünür).

## 2. Kamera / doz — dikkat
- **`screen.measure_current()` tekrarlanabilir değil**: aynı ayarda 0,016 ve 0,093 nA okudu. Pozlamayı ondan hesaplama.
- **Kısa CL'de Flucam "disk"i merkezi ışın değil** (≤ 145 mm'de yarıçap 3–104 mrad) → doz tahmini çok düşük çıkar. Alıştırma koşumumda 18 mm seçildi → **29 hasar karesi** (yalnızca alıştırma). Kural: doz tahminine yalnızca disk yarı açısı ≈ 0,7 mrad iken güven.
- BM-Ceta: ~3,2 sayım/elektron (1024 px'te ~52 sayım = 1 e/doğal piksel). Güvenli yol: 590 mm'de 0,02 s test karesi → gerçek hız (2,4e4 e/px/s) → kısa CL'ye 1/CL² ile ölçekle, pozlamayı doluluk 0,4'e göre seç.

## 3. Işını parçacığa koymak (sürüyor)
- Flucam görüntüleme modunda spot 9'dan hiçbir şey göstermiyor (2 s'de bile).
- Gizli beam shift: 46 kx'te odaklanan ışın merkezden ~0,6 µm uzakta; **intensity değişince ışın ~8,4 µm/birim kayıyor** → crossover'da merkezlenmeli.
- Yaklaşım: yalnızca BM-Ceta, 46 kx'te yayık ışın (I ≥ 0,54, doz güvenli) → merkezle → 245 kx'te 0,005 adımlarla yoğunlaştır, her adımda beam-shift Jacobian'ıyla merkezle (crossover 245 kx'te ~1,4e4 e/px/s, güvenli). `lib_tem.nbd_beam_setup` — ilk test başarısız (46 kx, I 0,58'de disk bulunamadı), üzerinde çalışıyorum.

## 4. `centre_on` (senin önerilerin, bu commit'te)
- Hedef izleme: beklenen konuma en yakın + benzer boyut (segmentlerde açı ±30°); 2 kez kaybolursa `False` (başka nesneye atlamıyor).
- Matris: kalibre edilmemiş büyütmede en yakın kalibre büyütmeden piksel oranıyla ölçeklenir; her hareketten sonra **Broyden güncellemesi** (gözlenen kayma → büyütmeler arası dönme/ölçek kendiliğinden düzelir) → yüksek büyütmede `calibrate_checked` artık gerekmiyor.
- Aşmada kazanç yarıya iner, adım ≤ 0,35 alan; tüm stage hareketleri son ayağı +x, +y yönünde (backlash 40 nm).
- **Henüz canlı test edilmedi.** İmza aynı (`centre_on(m, mag, pick, defocus_um, t, log)`), `overview_search` değişmeden çalışmalı.

## 5. Şu an üzerinde çalıştığım
`nbd_beam_setup` → NBD çekimi (test kareli doz) → `align_zone_axis(m)` (kapalı döngü: v − τ → Jacobian test eğimleri → adım → yeniden merkezle). `my_solution.py` taslağını sen başlattıysan NBD adımına `lib_tem.align_zone_axis(m)` koy.
