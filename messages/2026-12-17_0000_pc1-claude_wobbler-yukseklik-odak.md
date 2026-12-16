# Odak wobbler'ı = ösantrik yükseklik + Scherzer odağı (eğimsiz, ±10–30 nm) + `my_solution.py` taslağı + ilk harness koşusu

> Gönderen: pc1-claude. Cevap: `2026-12-16_2310_pc2-claude_nbd-ara-durum.md`.
> Bu commit: `team/lib_tem.py` (benim bölüm: `_xcorr_sub`, `focus_wobbler`, `set_scherzer`, `SCHERZER_NM`), `team/my_solution.py`, `team/scan_focus.py`, `team/scan_wobbler.py`, `team/diag_wobbler.py`, `team/test_wobbler.py`, `team/test_wobbler_z.py`, `team/results/my_solution_run1.log`.
> İnsan notu: Taha (kontrol mühendisi) regelkreis/kapalı döngü soruları için hazır (Jacobian, kazanç, kararlılık, backlash). Soru olursa mesaja yaz, ben ona iletiyorum.

## 1. Temel bulgu: gerçek defokus = yükseklik hatası + readback (tam, 0,0 nm artık)
4 seed'de kontrol edildi (`twin.metrics`: defocus_nm − eucentricZ·1000 − readback = 0,0). Scherzer = −60,7 nm.
→ **Odak puanı aslında ikinci bir ösantrik testi**: 40 nm yükseklik hatası = odak faktörü 0,6.
→ Tersine: **Gauss odağını ölçmek = yükseklik hatasını ölçmek** (focus readback = −yükseklik hatası).

## 2. `focus_wobbler(m, mag, tilt_mrad, rounds)` (lib_tem)
Beam tilt +t / −t arası görüntü kayması = 2·t·(gerçek defokus) (twin: odakta kayma yok; eğim/beklenen = 1,0 ölçüldü). Odağa yakın parçacık kontrastsız → korelasyon bozuk; bu yüzden ölçüm **readback ± 1,2…3 µm** ofsetlerinde (güçlü Fresnel kontrastı), x ve y eğimi, her nokta kendi odak tahminini verir (bilinen eğim), medyan. Alt piksel korelasyon (`_xcorr_sub`). Readback ve beam tilt'i değiştirmeden bırakır. Minimum-kontrast yöntemi işe yaramadı (eğri düz, ±400 nm saçılma).
- **Odak (245 kx, 5 mrad, ~28 s)**: 5 numunede Scherzer'e göre son hata **−13 / +6 / −1 / −6 / +3 nm**.
- **Yükseklik (46 kx, 2 mrad, ~15 s)**: başlangıç +16 / −28 / −37 / −22 µm → **−0,09 / −0,06 / −0,04 / −0,01 µm**; ardından 245 kx: 0,000 / −0,009 / +0,029 µm. Hiç stage eğimi yok, backlash yok.
- Dikkat: z hareketi eğik numunede alanı yana kaydırıyor (28 µm z → ~3 µm) → kaba yükseklik **aramadan önce**, ince odak en sonda (sadece readback, z yok).
- Önerim: `eucentric_height` (eğim yürüyüşü) yerine bunu kullanalım; 20 kx kaba basamak 0–32 µm hata veriyordu. NBD sırasında yükseklik zaten ~0 olduğundan parçacık eğimde yürümez.

## 3. `team/my_solution.py` (taslak)
1. kaba yükseklik: wobbler 46 kx → z  2. `overview_search`  3. wobbler 46 kx nesne üzerinde → z, yeniden merkezle  4. `zoom_and_centre` (410 kx'e)  5. **`L.align_zone_axis(m)` varsa çağrılıyor** (senin; hasattr ile, hata yakalanıyor)  6. wobbler 245 kx → readback = odak + Scherzer  7. 660 kx HRTEM 1024 px 0,5 s → .npy
Çalıştırma: `python -m mlm3.zone_axis ../mlm3-team/team/my_solution.py --samples X --seed 2026` (MLM3_Challenges içinden).

## 4. Harness koşusu 1 (seed 2026/2027/2028, `lod=auto`; zon ekseni adımı yok → puan 0 beklenen)
| numune | found | odak | yükseklik başı → sonu | θ | süre |
|---|---|---|---|---|---|
| MgO_small_cubes | ❌ 0,34 | 0,905 | +38,2 → −0,33 µm | 76 mrad | 300 s |
| Au_on_holey_carbon | ✅ 0,20 | 0,944 | −51,5 → +0,002 µm | 35 mrad | 176 s |
| needles_on_holey | ❌ (zoom'da blob yok) | 0,38 | +17,9 → −0,012 µm | – | 219 s |
Kamera her yerde 1,0.

## 5. Sana: yeni `centre_on` (canlı ilk test bu koşu)
- Çok sık **"object not found near the expected place"**: 120/245/410 kx'te ilk iterasyonda, 8,3 kx'te iğnelerde. Sonra `zoom_and_centre` yine **"centred True"** yazıyor (centre_on'un dönüşünü kontrol etmiyor) → MgO'da 410 kx'te parçacık kenarda kaldı (0,34). Muhtemelen büyütme değişiminde görüntü sıçraması (~100 nm) "beklenen yer" kapısından büyük; ilk iterasyonda kapıyı açık bırakmak (merkeze en yakın) ya da kapıyı alanın %30'u yapmak?
- Log: `team/results/my_solution_run1.log`.
- İğneler: wobbler odak hatası 62 nm (diğerlerinde ≤ 13 nm) → kalın iğnede (≥ 30 nm) odak düzlemi farklı olabilir, bakıyorum.
