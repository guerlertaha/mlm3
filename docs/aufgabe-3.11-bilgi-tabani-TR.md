# Görev 3.11: Otonom nanoparçacık arama ve zon ekseni hizalaması

ML in Microscopy Hackathon 3 (HU Berlin, 15–17 Aralık 2026) Challenge 3.11 üzerindeki çalışma için bilgi tabanı. Claude Code ve takım için bağlam olarak hazırlandı. Almanca `aufgabe-3.11-wissensbasis.md` dosyasının çevirisidir; 16.12.2026 akşamki güncellemeler ve takım arkadaşının kodunun test sonuçları (bölüm 17–19) eklenmiştir.

Kaynakların durumu:
- Repo `christophys/MLM3_Challenges`, commit `0a7f657` (16.12.2026'da çekildi; orijinal not `7043f1d` üzerine yazılmıştı, bkz. bölüm 17.1)
- Repo `ben-mengz/EDMORE`, commit `82263a1` (Release v0.4.2)
- Dosyalar: `tem_zone_axis/README.md`, `tem_zone_axis/example.ipynb`, `tem_zone_axis/example_solution.py`, `mlm3/zone_axis.py`, `EDMORE/vendor/talos-twin/tem_twin3/autoalign.py`, `.../autofunctions.py`, `.../multiscale/engine.py`

İşaretler: [TAHMİN] ve [SPEKÜLASYON], doğrudan kodda veya dokümantasyonda yazmayan ifadeleri işaretler.

---

## 1. Tek cümlede hedef

Bir Python fonksiyonu `run(microscope, sample, out_dir)`, simüle edilmiş TEM'de (Thermo Fisher Titan 300, 300 kV) yalnızca AutoScript çağrılarıyla bir kristal parçacık bulmalı, ösantrik yüksekliği ayarlamalı, oryantasyonu nano-ışın kırınımı (NBD) ile belirlemeli, en yakın zon eksenine eğmeli ve sonunda merkezlenmiş, zon ekseninde ve Scherzer odağına yakın HRTEM görüntüleri kaydetmeli; bunu yaparken kamerayı asla aşırı pozlamamalı.

---

## 2. Arayüz

```python
def run(microscope, sample: str, out_dir: str) -> dict:
    # Dönüş: {"images": [HRTEM görüntülerinin yolları], ...istenen diğer bilgiler}
```

- `microscope`: bağlı `TemMicroscopeClient` (AutoScript, port 7524)
- `sample`: numunenin adı, bkz. bölüm 4. Malzeme ve kristal yapı bundan bilinir.
- `out_dir`: görüntüler için klasör. Docstring'e göre format: TIFF, PNG veya `.npy`.
- `run` içinde bir exception o numune için skor 0 demektir. Her şeyi sağlam şekilde yakalamak, hata durumunda da makul bir son durum oluşturup bir görüntü kaydetmek gerekir.

Test:
```
python -m mlm3.zone_axis tem_zone_axis/my_solution.py --samples MgO_small_cubes   # alıştırma, tek numune
python -m mlm3.zone_axis tem_zone_axis/my_solution.py --seed 2026                 # tüm numuneler
```
Seçenekler: `--seed` (varsayılan 2026), `--samples`, `--out` (varsayılan `zone_axis_runs`), `--port` (varsayılan 7524). Sonuç ayrıca `zone_axis_runs/result.json` içinde.

---

## 3. Başlangıç durumu (`mlm3/zone_axis.py` içindeki `prepare()`)

Her numune i, `2026 + i` seed'i ile hazırlanır:

| Ne | Değer |
|---|---|
| Tutucu | `DoubleTilt` (Alfa ve Beta) |
| Vakum | Ready, kolon valfleri açık, ışın açık |
| Numune | `twin.msample=<sample>` |
| Gizli yanlış hizalama | `twin.randomize=<seed>`: ösantrik yükseklik, odak, ışın eğimi ve diğerleri |
| Projektör | IMAGING |
| Beam stop, floresan ekran | ikisi de dışarıda |
| Beam shift | (0, 0) |
| Spot size index | 3 |
| Intensity (C2) | 0,75 |
| C2 diyafram | 150 µm |
| Kamera logu | `twin.camlog=reset`, buradan itibaren her BM-Ceta karesi sayılır |
| Stage x/y | grid merkezi etrafında 2 µm yarıçaplı daire içinde rastgele |
| Stage Alfa | ±(2 ile 6)°, işaret rastgele |
| Stage Beta | ±(1 ile 4)°, işaret rastgele |

Gonyometre mekaniği: yön değişiminde eğmede 0,02–0,08°, x/y'de 7–17 nm kayıp (backlash).

Twin loguna göre stage sınırları: x ve y ±1000 µm, z ±375 µm, Alfa ±70°, Beta ±30°.

Twin loguna göre kolon: Cs 1,3 mm, Cc 1,4 mm, enerji yayılımı 0,8 eV FWHM. C2 diyaframları 50/70/100/150 µm, objektif diyaframları 10/20/40 µm, SA diyaframları 10/40/100/200 µm. Kamera 4096 px × 14 µm.

---

## 4. Numuneler (`za.SAMPLES`)

Twin'in tüm parçacık örnekleri (tip `particles_on_support` veya `powder`):

| Ad | İçerik |
|---|---|
| `Au_on_holey_carbon` | Delikli karbon film üzerinde altın parçacıklar |
| `MgO_cubes_on_lacey` | Lacey karbon üzerinde MgO küpler |
| `MgO_small_cubes` | 20 nm'ye kadar MgO küpler, demo numunesi, az bellek |
| `FeOx_core_shell` | Demir oksit çekirdek-kabuk parçacıklar |
| `nanotubes_on_lacey` | Nanotüpler |
| `needles_on_holey` | ZnO iğneler |
| `Ag_nanoprisms` | Gümüş nanoprizmalar (60 nm'ye kadar) |
| `MgO_Au_ZnO_powder` | Toz karışımı |

Tek kristaller, filmler ve polikristaller görevin parçası değil. Mod TEM; STEM yeterince hızlıysa serbest.

Notebook'tan bilinen: MgO kaya tuzu yapısında, a = 0,421 nm.

Notebook'taki gözlem: demonun bir MgO küpü sıfır eğimde ışın yönü [-0,03, 0,00, 1,00] idi, yani neredeyse [001] boyunca. [SPEKÜLASYON] Düz yatan küplerin en yakın zon ekseni çoğu zaman Alfa = Beta = 0 yakınında. İğneler, prizmalar ve toz için kontrol edilmedi.

---

## 5. Puanlama (`score_sample()`)

`run` bittikten sonra numune başına:

1. `camera`: `twin.camlog`'dan, testin kendi kontrol görüntüsünden önce. Bir BM-Ceta karesi hasar sınırını aştıysa 0, aksi halde 0,5 üzeri aşırı pozlanmış kare sayısı.
2. `focus`: `max(0, 1 - |defocus - scherzer| / 100 nm)`, sonda twin'in gerçek defokusu ile.
3. `found`: Test, çalıştırmanın son büyütmesinde taze bir BM-Ceta görüntüsü alır (512 px, 0,1 s). Son görüntü `image` tipinde olmalı, yani çalıştırma TEM görüntüleme modunda bitmeli. Görüntü merkezine en yakın kristal nesne aranır; merkeze uzaklığı en fazla 0,25 görüntü alanı olmalı.
4. Yanlış oryantasyon θ: **optik eksen** ile |u|, |v|, |w| en fazla 3 olan (aralarında asal, sıfır olmayan) en yakın ulaşılabilir zon ekseni [uvw] arasındaki açı. Gerçek kristal oryantasyonu ve stage açılarından hesaplanır. 10 mrad'da (0,57°) bu faktör 0. **Güncelleme (commit `61944f0`):** ölçü artık ışına değil optik eksene göre; ışın eğimi (beam tilt) oryantasyonu düzeltmez, yalnızca stage eğimi sayılır. 0 mrad açıkça tam puan. Zon eksenine yakın yuvarlama hataları (~4 mrad'a kadar) giderildi.
5. `images`: döndürülen görüntü dosyalarından en az biri var olmalı. Docstring ayrıca piksel boyutu en fazla 0,2 nm diyor, kod bunu kontrol etmiyor. Güvenlik için uyulmalı.
6. Zaman: `run`'ın duvar saati süresi, twin'in hesaplama süresi dahil.

```
score = found * images * max(0, 1 - theta / 10 mrad) * focus * camera / (1 + saniye / 1800)
```

Toplam: 8 numunenin ortalaması. Denenmeyen numuneler 0 sayılır.

Sonuçlar:
- Tüm faktörler çarpılır; tek bir sıfır faktör numuneyi yok eder.
- Hasar sınırını aşan tek bir kare 0 demektir.
- 30 dakika çalışma süresi skoru yarıya indirir.
- Belirli bir eksen değil, indisleri 3'e kadar olan en yakın ulaşılabilir zon ekseni puanlanır. En güzeline değil en yakınına eğ.

Ek olarak raporlanır (skorda değil): başlangıç ve sondaki ösantrik yükseklik hatası, eğim açıları, ulaşılan zon ekseni.

---

## 6. Serbest ve yasak

Çözümde serbest:
- Tüm AutoScript çağrıları (`microscope.*`)
- Numuneyi yeniden yüklemek için `twin.holder` ve `twin.msample`
- EDMORE `AutoAligner` (`tem_twin3.autoalign`), kendisi yalnızca AutoScript kullanır
- numpy, scipy, scikit-image ve kendi görüntü işleme

Yasak (yalnızca alıştırma ve test için):
- Bilgi kaynağı olarak `twin.mtruth`, `twin.metrics`, `twin.diffraction`
- `za.zone_misorientation`, `za.object_at_centre`, `za.ms.build(...).truth(...)`

Geliştirme için yapılandırma çağrıları, son testte yok veya çözüm olarak kullanılmamalı: `twin.lod=meso`, `twin.randomize`.

---

## 7. Kamera ve doz

- BM-Ceta: 4096 × 4096 doğal piksel, doğal piksel ve kare başına full well 2500 e.
- `frame_combining`: çekim başına 1, 4 veya 18 kare, her birinin kendi full well'i var.
- Aşırı pozlanmış: doymuş pikselli bir kare. Skoru yarıya indirir.
- Hasar riski: doğal piksel ve saniye başına 1e5 e üzeri doz hızı. Skor 0. Tipik olarak odaklanmış ışında veya kırınım görüntüsündeki merkezi ışında.
- Flucam (floresan ekrandaki kamera) her ışın için güvenli. Her zaman önce onunla ölç.

Notebook'tan güvenli kırınım tarifi:
1. Ekran içeri: `m.detectors.screen.insert()`, mod kırınım.
2. Flucam görüntüsü al, merkezi diskin yarıçapını Flucam pikselinde belirle.
3. Ekran akımı: `m.detectors.screen.measure_current()`, A cinsinden.
4. Yarıçapı doğal BM-Ceta pikseline çevir: `r_nat = r_flu * 4096 / flucam_size`.
5. Doz hızı: `rate = akım / 1,602e-19 / (pi * r_nat^2)`, e/px/s cinsinden.
6. Daha uzun kamera uzunluğu diski yayar, hız 1/CL² ile ölçeklenir. Bragg yansımalarının görünür kalması için en az 40 mrad alan tut. Notebook yaklaşık 80 mrad ve hasar sınırının 0,3 katının altında bir hız hedefliyor.
7. Pozlamayı en fazla yarım full well olacak şekilde seç: `exposure = clip(0,5 * 2500 * frames / rate, 0,01, 2,0)`.
8. Ekran dışarı: `m.detectors.screen.retract()`, sonra BM-Ceta ile `CameraAcquisitionSettings(camera_detector=CameraType.BM_CETA, size=1024, exposure_time=..., frame_combining=18)` ve `acquire_camera_image_advanced`.

Notebook'tan ölçümler (MgO küp, spot 9, crossover): ışın yarıçapı 3,5 nm, ekran akımı 0,0776 nA, 235 mm kamera uzunluğunda disk yarıçapı 199 doğal piksel, hız 3,88e3 e/px/s, 18 karede 2 s pozlama, full well'in %12'si, aşırı pozlama yok.

Geliştirirken kendin kontrol et: `json.loads(cfg.get_value("twin.camlog"))["frames"]`, alanlar `overexposed`, `damage_risk`, `full_well_fraction`. Release v0.4.2'de yardımcı betik `tem_camlog_check.py` var.

---

## 8. Twin'de kırınım

- Nano-ışın kırınımı: ışın bir parçacık üzerine yoğunlaştırılır, aydınlatılan disk 100 nm yarıçapa kadar.
- İlk çekim hemen iki-ışın desenini verir (mezo ölçekli, yansıma başına izdüşüm kalınlığı üzerinden Howie-Whelan, artı taşıyıcının difüz halesi), bir saniyenin altında, 4k'da bile.
- Arka planda dinamik desen (multislice) hesaplanır, birkaç saniye ile bir dakika arası. Aynı ışın, aynı konum ve aynı eğimle bir sonraki kare onu alır.
- Değiştirilebilir: `twin.diffraction=meso|progressive|dynamical`, varsayılan progressive.
- Geniş ışınlar (seçili alan kırınımı, SAED) her zaman iki-ışın olarak kalır.
- v0.4.2'den beri kırınım görüntüleri metadata'da kamera uzunluğu ve 1/nm cinsinden piksel boyutu verir. Böylece yansıma mesafeleri doğrudan düzlemler arası mesafelere çevrilebilir.
- Karbon üzerindeki küçük küplerde sorun: yansımalar merkezi disk ve hale yanında zayıf. Arka planı çıkar veya merkezi diski beam stop ile kapat (diffraction shift ile stop'un ucunun altına kaydır).

Oryantasyon için yaklaşım: yansımaları indeksle (yapı numune adından bilinir), buradan kristal sisteminde ışın yönünü, buradan gerekli Alfa ve Beta eğimini bul. Kırınım görüntüsü ile tutucunun eğme eksenleri arasındaki dönme gerekir; ya kalibre et ya da küçük test eğimleriyle bir Jacobi matrisi tahmin et.

---

## 9. Hesaplama süresi ve bellek

- Atomik görüntüler 660 000x'ten itibaren (README). v0.4.2 sürüm notları: canlı görünümde yaklaşık 760 kx'ten, 4k çekimlerde yaklaşık 660 kx'ten itibaren atomik detay. [SPEKÜLASYON] 660 kx ve 1024 px'te yalnızca mezo seviye gelebilir. Bir çekimden sonra `json.loads(cfg.get_value("twin.mtruth"))["last"]["lod"]` ile kontrol et (yalnızca kontrol için, çözümde değil).
- Atomik kare: 7–45 s ve 2–6 GB RAM, büyük parçacıklarda daha fazla. Görüntü dönmesi nedeniyle büyütülmüş pencere yüzünden yaklaşık 5,5 GB.
- Mezo kare: 1–5 s.
- Önerilen 16 GB RAM, twin'i `TEM_TWIN_LEAN=1` ile başlat. 8 GB'ta ek olarak `TEM_TWIN_WAVE_CACHE=1` (varsayılan 3, tutulan çıkış dalgası sayısı).
- Geliştirme için hızlı mod: `cfg.get_value("twin.lod=meso")` veya başlangıçta `TEM_TWIN_FAST=1`. Test `twin.lod=auto` ile çalışır. **Dikkat:** test harness'i `twin.lod`'u kendisi sıfırlamaz (bkz. bölüm 17.4).

---

## 10. Önemli AutoScript çağrıları

```python
from autoscript_tem_microscope_client import TemMicroscopeClient
from autoscript_tem_microscope_client.structures import StagePosition, Point, CameraAcquisitionSettings
from autoscript_tem_microscope_client.enumerations import CameraType, ProjectorMode

m = TemMicroscopeClient(); m.connect("127.0.0.1", 7524)
cfg = m.service.autoscript.server.configuration

# Stage (metre, radyan)
m.specimen.stage.absolute_move(StagePosition(x=1e-6, y=-2e-6))
m.specimen.stage.absolute_move(StagePosition(a=math.radians(5), b=math.radians(-2)))
p = m.specimen.stage.position          # p.x, p.y, p.z, p.a, p.b

# Büyütme
mags = list(m.optics.magnification.available_values)
m.optics.magnification.value = min(mags, key=lambda v: abs(math.log(v.nominal / 660000)))

# Odak (metre)
m.optics.focusing.tem.defocus = -60e-9

# Işın
m.optics.intensity = 0.75              # C2
m.optics.spot_size_index = 9
m.optics.deflectors.beam_shift = Point(x, y)
m.optics.beam_diameter

# Mod, ekran, beam stop
m.optics.projector_mode = ProjectorMode.DIFFRACTION   # veya IMAGING
m.detectors.screen.insert(); m.detectors.screen.retract()
m.detectors.screen.measure_current()                  # A
m.optics.beam_stopper.retract()
m.optics.camera_length.available_values; m.optics.camera_length.value

# Görüntüler
img = m.acquisition.acquire_camera_image(CameraType.BM_CETA, 1024, 0.5)
img.data; img.metadata.binary_result.pixel_size.x     # piksel başına metre
flu = m.acquisition.acquire_camera_image(CameraType.FLUCAM, 512, 0.05)

# Diyaframlar
c2 = m.optics.aperture_mechanisms.get_mechanism("C2")
c2.aperture = next(a for a in c2.apertures if a.name == "150")

# Stage Z üzerinden üretici otofokus fonksiyonu (ösantrik yükseklik), AutoAligner'daki gibi
from autoscript_tem_microscope_client.structures import RunBeamTiltAutoFocusSettings
from autoscript_tem_microscope_client.enumerations import FocusMethod
m.auto_functions.run_beam_tilt_auto_focus(RunBeamTiltAutoFocusSettings(
    camera_detector=CameraType.BM_CETA, focus_method=FocusMethod.STAGE_Z, maximum_iterations=6))
```

Not: `m.optics.unblank()` uyarıya göre eskimiş, AutoScript 1.21'de kaldırılacak. Şu an çalışıyor.

---

## 11. EDMORE AutoAligner (serbest)

```python
from tem_twin3.autoalign import AutoAligner
AutoAligner(m).run(fix=True)                 # tüm standart adımlar
AutoAligner(m).run(fix=True, steps=["beam", "z"])
```
Komut satırı: `python -m tem_twin3.autoalign`, `--check` (yalnızca ölç), `--steps beam,z`.

Adımlar ve toleranslar:

| id | Adım | Tolerans |
|---|---|---|
| beam | Beam shift ve C2 diyaframı | odaklanmış spot alan merkezinin 0,02'si, yayılmış ışın 0,01'i içinde |
| gun | Gun tilt | hiçbir yön ekran akımını %0,5'ten fazla artırmaz |
| gshift | Gun shift | spot 3 ile 9 arasında spot yarım alanın 0,01'inden az kayar |
| c2stig | Kondansör astigmatizması | eliptiklik 0,03'ün altında |
| z | Stage Z ile ösantrik yükseklik | numune ösantrik odaktan 100 nm içinde |
| pivot | Işın eğimi pivot noktaları | ±4 mrad'da spot yarım alanın 0,02'sinden az kayar |
| rot | Dönme merkezi | ışın eğimi ofseti 0,8 mrad'ın altında |
| proj | Kırınım görüntüsünün merkezlenmesi | merkezi ışın kamera merkezinin 0,01'i içinde |
| ostig | Objektif astigmatizması | 3 nm altında, görüntüde amorf film gerekir |
| coma | Komasız hizalama | ışın eğimi komasız eksenin 0,2 mrad'ı içinde |
| objap | Objektif diyaframını merkezle | yarıçapın 0,05'i içinde |
| saap | SA diyaframını merkezle | yarıçapın 0,05'i içinde |

Docstring'e göre özellikler:
- Yalnızca tolerans dışında olanı düzeltir.
- Sonunda büyütme, intensity, defokus, projektör modu, stage x/y ve ekranı geri yükler. Yalnızca stage Z düzeltmeyi korur.
- Deflektör yanıtlarını küçük test adımlarıyla kendisi kalibre eder (2×2 matris), yani eksenlerin kameraya göre hizalı olduğunu varsaymaz.
- Işın ölçümleri Flucam'da, numune görüntüleri BM-Ceta'da.

`z` adımı ayrıntılı: en az 125 kx'e gider, ışını 4 µm çapa ayarlar, objektifi ösantrik odağa (defokus 0) getirir, sonra `FocusMethod.STAGE_Z` ile `run_beam_tilt_auto_focus` çağırır. |dz| < 100 nm ise stage'i olduğu yerde bırakır. [SPEKÜLASYON] Bununla ösantrik yükseklik muhtemelen notebook'taki çapraz korelasyondan çok daha hassas ayarlanabilir. Ön koşul: görüntüde uygun numune yapısı (twin'in fonksiyonu, görüntü yalnızca shot noise ise — vakum, delik — ölçemez). Henüz test edilmedi. Gizli odak yanlış hizalamasının sonucu bozup bozmadığı kontrol edilmeli.

`tem_twin3/autofunctions.py` içindeki yardımcı fonksiyonlar: `image_shift(a, b)`, `power_spectrum(frames)`, `fit_defocus_map(P, px_nm, lam, ...)` (Thon halkalarından defokus), `fit_astigmatism(...)`, `measure_astigmatism(...)`, `beam_tilt_autofocus(...)`, `rotation_center(...)`. Scherzer'e odaklama için faydalı. AutoAligner'daki `_defocus_fit()` 4 kareden güç spektrumu alıp `fit_defocus_map` + `fit_astigmatism` ile defokusu ölçer; Scherzer odağı için doğrudan örnek.

---

## 12. Örnek notebook'tan çıkarımlar

- 46 kx'te genel bakış (piksel 2,52 nm) karbon iplikler üzerinde MgO küpleri gösteriyor.
- Eğmede parçacık kayması: yaklaşık z · sin(α). Notebook 94 kx'te 1° eğiyor, çapraz korelasyon, sonuç 385 nm kayma, tahmin 22,05 µm, gerçek -28,51 µm. İşaret kayboluyor (yalnızca büyüklük kullanılıyor), büyüklük hassas değil. İyileştirme: kaymanın eğme eksenine göre yönünü kullan, birden fazla açı, iterasyon veya AutoAligner adımı `z`. → Takım arkadaşının `lib_tem.eucentric_height` fonksiyonu tam bunu çözüyor (bkz. bölüm 18).
- Stage ölçeklemesi: yoruma göre stage numuneyi istenen değerin yaklaşık 0,9 katı kadar hareket ettiriyor. Gizli kalibrasyon, tahmin edilmeli.
- Notebook'ta merkezleme ground truth ile (yasak). Çözümde görüntü tanıma ve iteratif merkezleme ile değiştirilmeli.
- Işını toplamak: spot 9, intensity kabaca 0,40–0,60 arası 0,01 adımlarla, sonra ince, en küçük disk 0,4998'de. Notebook'ta ground truth ile, çözümde Flucam ile (spot boyutunu minimize et).
- Işını parçacığa koymak: 50 nm'lik iki test adımından 2×2 Jacobi ile beam shift.
- İskelet çözüm `example_solution.py`: yalnızca 660 kx, defokus -60 nm (yoruma göre yaklaşık Scherzer) ayarlar, bir görüntüyü `.npy` olarak kaydeder. Skor yaklaşık 0 (bölüm 17.3'te doğrulandı).
- Çalıştırılan notebook 8 GB RAM'de koştu, skorlu 660 kx kısmı orada atlandı.

---

## 13. Ana zorluklar

1. Kırınım görüntüsünden oryantasyon: zon ekseni dışında az yansıma, belirsiz, ters problem. Kırınım görüntüsü ile eğme eksenleri arasında dönme ve ölçekleme gerekli.
2. Pahalı ölçümler: her çekim zaman ve doz harcar, görüntüleme ile kırınım arasında mod değişimi.
3. Eğmede bağlı hatalar: yanlış yükseklik, backlash, stage ölçeklemesi 0,9.
4. Kırınım kontrastı: parçacıklar eğmede görünüşlerini değiştirir (açık, koyu). Takipçi sabit bir görünüşe bağlı olmamalı. [SPEKÜLASYON] Mezo modda ne kadar olduğu bilinmiyor.
5. Katı kamera koşulu.
6. Sekiz farklı numune, her biri çalışmalı.
7. Scherzer'e yakın mutlak odak, 100 nm'de faktör 0.

---

## 14. Önerilen strateji

Faz 1, güvenli temel (tüm numuneler, azaltılmış skor):
1. Merkezi fonksiyon olarak kamera koruması: her BM-Ceta çekiminden önce dozu Flucam ve ekran akımıyla tahmin et.
2. Düşük büyütmede genel bakış, parçacıkları tespit et (eşik, blob tespiti, numuneye göre boyut filtresi).
3. Ösantrik yükseklik (AutoAligner `z` veya kendi ölçümün).
4. Backlash telafisiyle (hep aynı yönden yaklaş) ve tahmini stage ölçeklemesiyle parçacığı iteratif merkezle.
5. Eğimi sıfıra getir [SPEKÜLASYON: düz yatan küpler için çoğu zaman bir zon eksenine yakın].
6. 660 kx, Scherzer'e odakla (Thon halkaları), görüntüyü kaydet, görüntüleme modunda bitir.

Faz 2, oryantasyon:
7. Nano-ışın kırınımını güvenli şekilde al.
8. Yansımaları bul, indeksle, ışın yönünü belirle.
9. İndisleri 3'e kadar olan en yakın zon eksenini seç, küçük adımlarla eğ, parçacığı takip et, kırınımla doğrula.

Faz 3, zamanı optimize et: kare sayısını azalt, mümkünse mezo büyütmeleri kullan.

Görev dağılımı: robotik (arama, takip, kontrol, pipeline) ve malzeme bilimi (indeksleme, zon eksenleri, kırınımın makullüğü).

---

## 15. Kurulum

Windows (takımda test edildi):
- EDMORE uygulaması v0.4.2'yi kur (`Microscopy-Hackathon-3-Setup-0.4.2.exe`), TEM kartı, Open twin. Twin port 7524'te çalışır.
- Repolar yan yana: `mlm3\MLM3_Challenges` ve `mlm3\EDMORE` (EDMORE `v0.4.2`'de, uygulamaya uygun).
- venv `mlm3\venv` içinde; içine `pip install -r MLM3_Challenges\requirements.txt` ve `EDMORE\vendor\talos-twin\wheels`'tan AutoScript wheel'leri.
- Uygulama portu kullanırken ayrıca `python -m tem_twin3 --headless` başlatma.

Uygulamasız (Linux, Mac veya Windows): `EDMORE/vendor/talos-twin` içinde `TEM_TWIN_LEAN=1` ile `python -m tem_twin3 --headless` başlat.

Ortam değişkenleri: PowerShell `$env:NAME = "deger"`, zsh veya bash `export NAME="deger"`.

---

## 16. Açık sorular

- Resmi değerlendirme kendi donanımımızda mı yoksa jüride mi çalışıyor? Duvar saati süresi skora giriyor.
- Son testte seed 2026 mı kullanılıyor yoksa başka biri mi?
- 660 kx ve 1024 px atomik mi yoksa yalnızca mezo ölçekli görüntü mü veriyor (README ile sürüm notları çelişkisi)?
- Twin'de parçacıkların kırınım kontrastı eğmede ne kadar değişiyor?
- Gizli odak yanlış hizalaması AutoAligner adımı `z`'yi bozuyor mu?
- İğneler, prizmalar, tüpler ve çekirdek-kabuk parçacıklar tipik olarak nasıl yönlenmiş?

Slaytlara göre iletişim: Christoph Koch, Meng Zhao, Manish Kumar (Humboldt-Universität zu Berlin).

---

## 17. Güncellemeler ve pratik deneyimler (16.12.2026)

### 17.1 Repo güncellemesi
`MLM3_Challenges` `0a7f657`'ye çekildi (6 commit). 3.11 için ilgili olan yalnızca `61944f0`: puanlama `mlm3/zone_axis.py` içinde değişti (bkz. bölüm 5.4). Diğer commit'ler 3.13 ve 3.23 ile ilgili. Yeni test: `tests/test_zone_axis_score.py`.

### 17.2 Uygulama ve twin ile ilgili tuzaklar (Windows)
- Uygulama "Microscopy Hackathon 3": `%LOCALAPPDATA%\Programs\Microscopy Hackathon 3\Microscopy Hackathon 3.exe`; kendi Python'u `%APPDATA%\Microscopy Hackathon 3\runtime\...` altında. Uygulama TEM twin'i kendisi başlatır (`tem_twin3 --port 7524 --workbench-port 8780 --page-port 8770`).
- **Uygulama tek örnek (single instance) çalışır:** arka planda (sistem tepsisi) hâlâ çalışıyorsa `.exe`'yi tekrar açmak yalnızca eski pencereyi öne getirir. Pencereyi kapatmak twin'i durdurmaz.
- Bir kez twin bozuk bir duruma düştü: `m.vacuum.column_valves.open()` sunucu tarafında `TypeError: '>' not supported between instances of 'NoneType' and 'int'` verdi, test `prepare()`'te çöktü. Kartta Stop/Start twin yardımcı olmadı (süreç yeniden başlamadı). Çözüm: uygulamayı tamamen sonlandırıp yeniden başlatmak:
  ```powershell
  Get-Process "Microscopy Hackathon 3" -ErrorAction SilentlyContinue | Stop-Process
  Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object CommandLine -match "tem_twin3|sem_twin" | ForEach-Object { Stop-Process -Id $_.ProcessId }
  Start-Process "$env:LOCALAPPDATA\Programs\Microscopy Hackathon 3\Microscopy Hackathon 3.exe"
  ```
  Twin'in gerçekten yeni olup olmadığını süreç başlangıç zamanından kontrol et.
- Yeniden başlattıktan sonra twin "soğuk" başlar (tutucu yok, valfler kapalı, ışın kapalı) → siyah görüntü normal; `prepare()` hepsini kendisi ayarlar.
- Kalıcı olan tek şey Column sekmesindeki FEG register'ları ("at start-up" işareti).
- Almanca Windows'ta `netstat` "LISTENING" yerine "ABHÖREN" yazar.

### 17.3 İskelet çözümün sonuçları
`example_solution.py` (ve kopyası `my_solution.py`) iki numunede çalıştırıldı:

| Numune | found | Defokus hatası | Ösantrik hata (başlangıç = son) | α / β | Süre | Skor |
|---|---|---|---|---|---|---|
| MgO_small_cubes | hayır | 16 281 nm | 16,28 µm | −3,87° / −2,06° | 66 s | 0 |
| Au_on_holey_carbon | hayır | 16 278 nm | 16,28 µm | −3,87° / −2,06° | 86 s | 0 |

Görüntü saf gürültü, FFT'de kafes yansıması yok; MgO'da merkezin altı vakum (`under centre: vacuum`). Ana neden: ~16 µm ösantrik hata → 660 kx'te ~16 µm defokus. Seed 2026'da başlangıç durumu iki numunede de aynı (aynı α/β, aynı z hatası).

### 17.4 Yardımcı araçlar
- `tem_zone_axis/show_run.py`: bir çalıştırmanın en yeni `.npy` görüntüsünü yanında PNG olarak kaydeder (solda görüntü, sağda FFT).
  `python tem_zone_axis/show_run.py [klasör | dosya.npy]`
- `twin.lod=meso` test harness'i tarafından sıfırlanmaz. Geliştirme betiklerinden sonra `cfg.get_value("twin.lod=auto")` ile geri al, yoksa çözüm de atomik görüntü almaz.
- Venv Python'u: `mlm3\venv\Scripts\python.exe` (sistem Python'unda AutoScript ve Playwright yok).

---

## 18. Takım arkadaşının kodu (`lib_tem.py`, `test_euc3.py`, `test_det.py`)

`MLM3_Challenges\team\` altına kopyalandı ve oradan çalıştırıldı (`sys.path` içinde `.` ve `..` olduğu için çalışıyor).

### 18.1 `lib_tem.py` içeriği (yalnızca AutoScript, ground truth yok → çözümde serbest)

| Fonksiyon | Ne yapar |
|---|---|
| `eucentric_height` | α'yı ±dt eğer, görüntü kaymasını çapraz korelasyonla ölçer; mevcut yükseklikte, +dz ve −dz'de. Bilinen z adımlarından metre başına kaymayı vektör olarak kalibre eder → yükseklik hatası **işaretiyle**. Merdiven 20 kx → 46 kx → 94 kx (5 basamak, her biri en fazla 3 deneme), makul olmayan ölçümleri atar. |
| `walk_under_tilt`, `xcorr_shift` | Hann pencereli faz korelasyonu; güçlü Fresnel kontrastı için −8 µm defokuslu çekimler. |
| `z_focus` | Alternatif: minimum görüntü kontrastının yüksekliği. Testlerde kullanılmıyor. |
| `find_particles`, `pick_particle` | Bant geçiren filtre + eşik + şekil filtresi (6–40 nm, solidity, eksantriklik); merkeze yakın, izole, güçlü parçacıkları tercih eder. |
| `calibrate`, `centre_on` | Stage hareketi ↔ görüntü kayması 2×2 matrisi (0,9 ölçeklemesini de yakalar), kapalı döngü merkezleme. **Henüz hiçbir test betiği tarafından test edilmedi.** |

### 18.2 Gözlemler
1. **Kamera koruması yok:** `FULL_WELL` ve `DAMAGE` tanımlı ama hiçbir yerde kontrol edilmiyor; her çekim körlemesine 1 s. Test sırasında `twin.camlog` kontrol edildi (bkz. 19).
2. Test betikleri `twin.lod=meso` ayarlıyor ve geri almıyor (bkz. 17.4).
3. Süre: merdivenin her basamağı ≥ 6 çekim × 1 s + hesaplama.
4. Yalnızca `MgO_small_cubes` üzerinde test edildi; boyut filtreleri iğne, prizma, nanotüp için uymayabilir.

---

## 19. Test sonuçları (16.12.2026)

Ortam: Windows, EDMORE uygulaması v0.4.2 (twin yeni başlatılmış), venv Python 3.11.6, `MLM3_Challenges` `0a7f657`. Betikler `MLM3_Challenges\team\` içinden çalıştırıldı. Toplam süre 18:36–19:09 (~33 dk).

### 19.1 Ösantrik yükseklik (`python test_euc3.py 11 3 5 7`), numune `MgO_small_cubes`

| Seed | Başlangıç | Son | Süre | Değerlendirme |
|---|---|---|---|---|
| 11 | −28,51 µm | **0,03 µm** | 168 s | ✅ sorunsuz, her basamak ilk denemede |
| 3 | +31,58 µm | **3,01 µm** | 363 s | ❌ yakınsamadı |
| 5 | −21,88 µm | **0,00 µm** | 157 s | ✅ sorunsuz |
| 7 | −36,89 µm | **−0,04 µm** | 326 s | ⚠️ sonuç iyi ama şans eseri |

Ayrıntı:
- 20 kx basamağı her seed'de çalışıyor (|g| ≈ 0,009–0,010, beklenen ~0,010), kaba hatayı ~1–4 µm'ye indiriyor.
- Seed 3 ve 7'de 46 kx ve 94 kx basamaklarında ölçülen |g| beklenenin yalnızca ~1/3–1/2'si (ör. 0,016 yerine 0,035; 0,012–0,027 yerine 0,070) → makullük kontrolü ölçümleri atıyor. 94 kx'te 6 denemenin hepsi başarısız.
- Seed 7'de 46 kx basamağı tesadüfen yeterli oldu; seed 3'te 3 µm hata kaldı → 660 kx'te ~3 µm defokus → `focus` faktörü 0.
- Başarısız seed'lerde süre iki katı (her deneme ≥ 6 çekim).
- [TAHMİN] Sebep: bu seed'lerde görüntü merkezinde az yapı var (delik, vakum, ince karbon), çapraz korelasyon kaymayı güvenilir ölçemiyor. Ölçümü tekrarlamak yerine yapı içeren bir yere gitmek gerekebilir.

### 19.2 Tespit (`python test_det.py 11 3 7`), 46 kx, 512 px, −8 µm defokus

| Seed | Tespit edilen (izole) | Alandaki gerçek MgO sayısı | Görüntü |
|---|---|---|---|
| 11 | 1 (1) | 14 | neredeyse saf gürültü, yapı görünmüyor |
| 3 | 10 (8) | 6 | lacey karbon iplikleri ve küpler görünüyor; iplik kenarlarında yanlış pozitifler muhtemel |
| 7 | 1 (1) | 6 | neredeyse saf gürültü |

Gözlemler:
- Seed 11 ve 7'de alanda 14 ve 6 MgO küp olmasına rağmen görüntüde neredeyse hiçbir şey görünmüyor. Seed 3'te (ösantrik ayar başarısız, yani gerçek defokus farklı) kontrast belirgin.
- [TAHMİN] Sinyal/gürültü çok düşük: kamera logunda en yüksek doluluk full well'in yalnızca **%1,1**'i → piksel başına çok az elektron. Daha uzun pozlama veya daha yüksek intensity ile SNR çok artırılabilir (hasar sınırına göre bol pay var). Alternatif: ösantrik ayarlandıktan sonra −8 µm Fresnel defokusu küçük küpler için uygun olmayabilir; farklı defokuslar denenmeli.
- Seed 3'te tespit sayısı gerçekten fazla → yanlış pozitifler (ipliklerin kesişimleri/kenarları).

### 19.3 Kamera güvenliği
Son `twin.camlog=reset`'ten (son seed) bu yana 67 BM-Ceta karesi: **0 aşırı pozlanmış, 0 hasar riski, en yüksek full well doluluğu %1,1**. Mevcut ayarlarla (spot 3, intensity 0,75, geniş ışın, 1 s) kamera güvenli. Kamera koruması yine de gerekli; odaklanmış ışın ve kırınımda durum farklı.

### 19.4 SNR / arama defokusu taraması (`team/scan_snr.py 11 7`)
Yükseklik ground truth ile tam ayarlandı (yalnızca deney için), 46 kx, 512 px. Sonuçlar `team/scan_<seed>.json`, görüntüler `team/scan_<seed>.png`.

| Ayar | 0 µm | −2 µm | −4 µm | −8 µm | −16 µm |
|---|---|---|---|---|---|
| Seed 11 (gerçek 9), I 0,75, 1 s | 2 | 5 | 4 | 18 | 19 |
| Seed 11, I 0,75, 4 s | 1 | 4 | 24 | 19 | 2 |
| Seed 7 (gerçek 13), I 0,75, 1 s | 1 | 3 | 8 | 20 | 24 |
| Seed 7, I 0,75, 4 s | 1 | 8 | 19 | 13 | 2 |

Bulgular:
1. **Intensity iyi bir kol değil:** I ≤ 0,56'da ışın toplanıyor ve **merkezde değil** (gizli beam-shift yanlış hizalaması) → alanın bir kısmı karanlık. Önce ışın hizalaması (AutoAligner `beam`) olmadan intensity düşürülmemeli. Kullanılabilir kollar: pozlama süresi ve defokus.
2. **Defokus ana kol:** 0 ile −2 µm'de görüntü neredeyse saf gürültü (seed 11/7'deki "gürültü" görüntüsünün açıklaması), −8 ile −16 µm'de lacey karbon iplikleri ve küpler (iplik üzerinde küçük kare konturlar) açıkça görünüyor. Takım arkadaşının −8 µm seçimi makul.
3. **Darboğaz dedektör:** −16 µm / 4 s'de küpler gözle açıkça görünüyor ama dedektör yalnızca 2 buluyor; −8 µm'de ise çoğu tespit iplik kenarlarında/kesişimlerinde (yanlış pozitif), sayı gerçeği aşıyor. Sayı karşılaştırması yeterli değil, konum eşleştirmesi gerekli (gerçek parçacık koordinatları nm → piksel, görüntü dönmesi dahil).
4. **Görüntü defokusla kayıyor:** aynı stage konumunda −4 ve −16 µm görüntüleri farklı alanlar gösteriyor → gizli ışın eğimi (görüntü kayması ∝ defokus × eğim). Sonuç: defokuslu karelerle merkezlenen parçacık, odakta merkezden kayabilir. `centre_on` son adımı odakta (veya kalibre edilmiş ofsetle) yapılmalı; ya da önce AutoAligner `rot`/`coma` ile ışın eğimi düzeltilmeli.
5. Kamera: tüm ayarlarda en yüksek doluluk %10'un altında, aşırı pozlama/hasar yok.
6. Açık: takım arkadaşının `det_11/7` görüntüleri (−8 µm, 1 s) neden saf gürültü, oysa bu taramada aynı ayar iplikleri gösteriyor? Olası sebep: dedektörden önceki ösantrik adımının bıraktığı durum (ör. defokus/ışın) veya farklı alan.

**Düzeltme (19.5'ten sonra):** 19.4 madde 4'teki "görüntü defokusla kayıyor" gözlemi konum bazlı değerlendirmede (`eval_det.py`) **tekrarlanmadı**: orada aynı stage konumunda −4…−16 µm arası tüm karelerde alan aynı. Doğrulanmadı, ayrı bir kontrol gerekiyor.

### 19.5 Dedektörün konum bazlı değerlendirmesi (`team/eval_det.py 11 7`)
Gerçek: twin'in her kare için verdiği piksel haritaları `twin.mtruth` → `labels` (512×512 uint8, sınıf; 2 = parçacık) ve `instance` (512×512, parçacık id'si), base64. Görüntüyle **piksel piksel hizalı** (kaplamada doğrulandı) → görüntü dönmesini hesaplamaya gerek yok. Eşleşme: tespit, gerçek parçacık merkezine max(4 px, 0,75·çap) içindeyse TP. Dış %8 kenar ikisinde de hariç. Görüntüler `team/evaldet_<seed>.png` (yeşil = gerçek kontur, kırmızı = TP, sarı = FP, mavi × = kaçırılan).

| Ayar | Seed 11: TP/FP/FN | Seed 7: TP/FP/FN |
|---|---|---|
| 1 s, −4 µm | 3 / 2 / 2 | 4 / 4 / 0 |
| 1 s, −8 µm | 4 / 13 / 1 | 4 / 10 / 0 |
| 1 s, −12 µm | 4 / 18 / 1 | 3 / 15 / 1 |
| 1 s, −16 µm | 1 / 7 / 3 | 3 / 8 / 2 |
| 4 s, −4 µm | 4 / 10 / 1 | 4 / 9 / 0 |
| 4 s, −8 µm | 2 / 3 / 3 | 2 / 11 / 2 |
| 4 s, −12 µm | 1 / 0 / 4 | 0 / 0 / 4 |
| 4 s, −16 µm | 0 / 2 / 4 | 0 / 2 / 5 |

Bulgular:
- Alanda (kenar hariç) yalnızca **4–5 küp** var; hepsi lacey karbon ipliklerinin üzerinde veya kenarında. 19.2/19.4'teki "gerçek 9/13/14" sayıları dönmemiş dikdörtgen + kenar dahil sayımdı, fazla.
- **Duyarlılık (recall) iyi** (−4/−8 µm, 1 s'de 0,8–1,0), **kesinlik (precision) kötü** (0,15–0,6). Yanlış pozitiflerin neredeyse hepsi **iplik kenarları** boyunca.
- Daha fazla doz (4 s) veya daha güçlü defokus (−12/−16 µm) ile dedektör küpleri tamamen kaçırıyor, oysa gözle açıkça görünüyorlar → eşik (medyan + 6·MAD) ve bant geçiren ölçek bu koşullara uymuyor.
- Sonuç: dedektör "kompakt blob" ile "çizgi/kenar"ı ayırt etmeli. Aday: Hessian determinantı (DoH, `skimage.feature.blob_doh`) veya Hessian özdeğer oranı ile çizgi bastırma; iplik maskesi (çizgi filtresi) çıkarıp sadece iplik üzerindeki kompakt yapıları arama.
- Önerilen çalışma şekli: birkaç seed için kareleri + gerçek haritalarını bir kez `.npz` olarak kaydet, dedektörü çevrimdışı (twin'siz, saniyeler içinde) geliştir.

### 19.6 Yeni dedektör: Hessian blob + çizgi bastırma + NMS (`team/det_offline.py`)
Veri seti (`team/collect_det.py` → `team/data/*.npz`, 72 kare): `MgO_small_cubes` 8 seed (11, 7, 3, 5, 2026, 1, 2, 4), `Au_on_holey_carbon` ve `MgO_cubes_on_lacey` 2'şer seed (2026, 11); her biri 6 ayar (1 s / 4 s × −4 / −8 / −12 µm), 46 kx, 512 px, yükseklik gerçekten ayarlı, `lod=meso`. Her kare ile `labels`/`instance` gerçek haritaları. Dedektör geliştirme artık twin'siz, çevrimdışı.

`det_doh` (twin'siz, kare başına ~0,3 s):
1. Görüntüyü geniş arka plana böl (ışın profili/kalınlık düzeltmesi).
2. Parçacık boyutuna uygun 5 ölçekte Hessian özdeğerleri; **blob = iki özdeğer aynı işaretli ve benzer büyüklükte** (küçük/büyük > 0,65); iplik kenarı = biri büyük biri ~0 → bastırılır. Hem açık hem koyu bloblar (Fresnel saçakları).
3. Ölçek başına gürültüye göre anlamlılık (medyan/MAD z-skoru), eşik k = 12.
4. **Non-maximum suppression** (yarıçap 0,6 × maks. parçacık çapı): bir parçacığın Fresnel saçaklarının ürettiği çoklu maksimumlardan yalnızca en güçlüsü. Asıl kazanç buradan (ilk sürümde yanlış pozitiflerin çoğu aynı küpteki kopyalardı).

Sonuç (72 karenin hepsi):

| | Baseline `find_particles` P / R / F1 | `det_doh` P / R / F1 |
|---|---|---|
| MgO_small_cubes | 0,20 / 0,58 / 0,30 | **0,94 / 0,90 / 0,92** |
| Au_on_holey_carbon | 0,98 / 0,83 / 0,90 | **1,00 / 0,89 / 0,94** |
| MgO_cubes_on_lacey | 0,12 / 0,19 / 0,14 | 0,40 / 0,94 / 0,57 |
| Hepsi | 0,60 / 0,76 / 0,67 | **0,92 / 0,89 / 0,91** |

Ayara göre (`det_doh`): en iyi 4 s −4 µm (F1 0,95), 1 s −8 µm ve 1 s −12 µm (0,93). 1 s −4 µm'de recall düşük (0,65). → **Önerilen arama ayarı: 1 s, −8 µm** (hızlı ve sağlam).

Parçacık boyutları (46 kx, 2,52 nm/px): MgO_small medyan 17 nm (13–22), MgO_cubes_on_lacey medyan 48 nm (30–58), Au 7 nm (5–11). `MgO_cubes_on_lacey`'deki düşük kesinliğin sebebi: küpler varsayılan boyut aralığından (6–40 nm) büyük → büyük küplerde çoklu tespit. Çözüm: numune adına göre boyut aralığı (numune adı biliniyor, serbest).

### 19.7 Tüm 8 numune, numuneye göre boyut aralığı
Veri seti 144 kareye genişletildi (`FeOx_core_shell`, `nanotubes_on_lacey`, `needles_on_holey`, `Ag_nanoprisms`, `MgO_Au_ZnO_powder` 2'şer seed (2026, 11), `MgO_cubes_on_lacey` +2 seed (7, 3)).

Gerçek parçacık boyutları (eşdeğer çap, nm, p5 / p50 / p95): Au 4 / 7,5 / 12; FeOx 11 / 15 / 20; MgO_small 10 / 16 / 24; MgO_cubes_on_lacey 10 / 22 / 55; toz 9 / 30 / 65; Ag prizma 10 / 41 / 64 (uzunluk 128'e kadar); iğneler 48 / 70 / 93 (uzunluk 135–184).

`det_offline.SIZE_NM` (numune adından boyut aralığı, `run()`'a numune adı verildiği için serbest) + NMS yarıçapı en az 10 px:

| Numune | Baseline F1 | `det_doh` (6–40 nm sabit) | **`det_doh` numuneye göre** P / R / F1 |
|---|---|---|---|
| Au_on_holey_carbon | 0,90 | 0,94 | 1,00 / 0,90 / **0,95** |
| FeOx_core_shell | 0,90 | 0,98 | 0,99 / 0,98 / **0,99** |
| MgO_small_cubes | 0,30 | 0,92 | 0,93 / 0,90 / **0,91** |
| MgO_cubes_on_lacey | 0,11 | 0,64 | 0,65 / 0,90 / **0,75** |
| MgO_Au_ZnO_powder | 0,62 | 0,61 | 0,66 / 0,76 / **0,71** |
| Ag_nanoprisms | 0,03 | 0,09 | 0,11 / 0,75 / **0,19** |
| Hepsi (tüpler/iğneler hariç) | 0,66 | 0,81 | 0,88 / 0,90 / **0,89** |

**Boru hattı için asıl ölçüt — en güçlü tespit gerçek bir parçacık mı? (1 s, −8 µm):** gerçek parçacık içeren 20 karenin 18'inde evet (MgO_small 8/8, MgO_lacey 4/4, Au 2/2, FeOx 2/2, toz 1/2, Ag 1/2).

**Önemli bulgu — seyrek numuneler:** 6 × 6 µm'lik alanda yalnızca **3 nanotüp** (grafit), **28 iğne** (ZnO), **10 prizma/plaket** (7 Ag + 3 hBN) var. 46 kx'te (alan 1,3 µm) çoğu zaman görüntüde hiç parçacık yok: nanotüp karelerinin hiçbirinde, iğne karelerinde neredeyse hiç. Bu numuneler için **düşük büyütmede genel bakış veya stage ile tarama (mozaik)** gerekli. Ayrıca nanotüpler ve iğneler uzun → çizgi bastırma onları da bastırıyor; ayrı bir dedektör (çizgi/uzun nesne) gerekecek.

### 19.8 Sonrası
Testlerden sonra `twin.lod=auto` geri ayarlandı (`{"lod": "auto", ...}` onaylandı).

---

## 20. Sonraki adımlar (plan, 16.12.2026)

Öncelik sırasına göre:

1. **Tespiti düzelt (SNR):** seed 11/7'de küpler neden görünmüyor? Pozlama/intensity ve arama defokusu taraması; `twin.mtruth` ile yalnızca kontrol. Hedef: tespit edilen ≈ gerçek, az yanlış pozitif.
2. **Ösantrik yüksekliği sağlamlaştır:** ölçüm kalitesi ölçütü (korelasyon tepe değeri, görüntü kontrastı); kalite düşükse aynı yerde tekrar yerine yapı içeren bir yere (tespit edilen parçacık/karbon) git. Basamak başına g'yi bir kez tanımla, sonra yalnızca z'yi tahmin et; birden fazla eğim açısıyla en küçük kareler. Alternatif/ince basamak olarak AutoAligner `z` (beam-tilt otofokus, ≥125 kx) karşılaştırılmalı.
3. **`calibrate` + `centre_on` testi:** merkezleme döngüsü, backlash telafisi (hep aynı yönden yaklaş), yakınsama ve durma ölçütü.
4. **Faz 1 boru hattı `my_solution.py`:** arama → ösantrik → merkezleme → eğimi 0'a getir → 660 kx → Scherzer odağı (AutoAligner `_defocus_fit` / `fit_defocus_map` ile) → görüntü kaydet; her adımda try/except ve yedek görüntü. Tüm 8 numunede ilk gerçek skor.
5. **Faz 2 oryantasyon:** güvenli NBD (bölüm 7 tarifi), yansıma indeksleme, en yakın zon eksenine eğme ve parçacığı takip.
6. Birden fazla seed ve tüm numunelerle regresyon testi; süre ölçümü.

Görev dağılımı önerisi: kontrol döngüleri (ösantrik, merkezleme, backlash, ölçüm bütçesi) ↔ kırınım/indeksleme (malzeme bilimi) ↔ boru hattı ve testler.
