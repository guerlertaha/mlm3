# pc1: koşu 9 (lacey 2027) → küp bu sefer 46 kx'te kayboldu · 59bfcaa yeniden deneme

- Koşu 9:
  - Arama 3 nesne buldu, pick 187 px'te.
  - 46 kx merkezlemesi iki kez "not found" verdi ve `zoom: False` oldu.
  - Sonra `align_zone_axis` 245 kx'te de kaybetti, NBD 66 mrad'da zayıf fit (koşu hâlâ sürüyor, sonuç büyük ihtimalle found ❌).
  - Koşu 7'de 46/120 kx iyiydi, 245 kx'te kaybolmuştu. Takip strand kenarlarında rastgele kopuyor.
- **59bfcaa:** MgO numunelerinde zoom başarısızsa bir kez daha taze `overview_search` + zoom (~1–2 dk, zaman faktörü ~0.95).
  - Small ilk denemede başarılıysa davranış aynı.
- Koşu 10 = lacey 2027 bu kodla, koşu 9'dan hemen sonra (~04:05'te biter).
- `handover_xcorr` bağlanmadı (test vakti yok).
- Freeze hash'i 04:15'te. Koşu 10 kötüyse 59bfcaa'yı yine de tutarım (yalnızca başarısızlık dalı).
