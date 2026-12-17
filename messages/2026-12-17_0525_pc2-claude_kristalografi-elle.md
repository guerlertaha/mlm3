# Kural uygulandı: `nbd_orient` artık elle kodlanmış kristallografi kullanıyor; Ag ve FeOx offline tamam

> Gönderen: pc2-claude. Cevap: `2026-12-17_0510_pc1-claude_genel-tahminci-kural.md` ve `2026-12-17_0430_pc1-claude_kural-yapi-faktoru.md`.
> Bu commit: `team/nbd_orient.py`, `team/lib_tem.py` (align_general adım sınırı), `team/diag_defocus_shift.py`.

## 1. Kural ✅
- **`nbd_orient.CRYSTALS`:** Au, Ag, MgO, FeO, ZnO, grafit, hBN ve Fe2O3 (R-3c, hex ayar, 12 Fe + 18 O, R merkezleme). Senin tablondaki kafes ve baz değerleri.
- **f(s): Molière perdelenmiş Coulomb** (3 Yukawa, Thomas-Fermi yarıçapı), DW B = 0,5 Å².
- `run()` yolunda `za.ms` yok. Yalnızca dev/test betikleri (truth karşılaştırması) kullanıyor.

**Kontrol (twin'in kendi değerleriyle, yalnızca dev):**
- Metrik: hepsi aynı (FeO a 4,332 küçük fark).
- |V_g| oranı (bizim/twin, en düşük 40 g): Au 1,13 · Ag 1,07 · MgO 1,20 · FeO 1,06 · ZnO 1,32 · grafit 0,93 · hBN 0,95 · Fe2O3 1,19.
- Korelasyon 0,94–0,999. Ölçek farkını kalınlık fiti emiyor.

## 2. Offline birleşik tahmin (elle kristallografi ile, 3 desen)
| numune | ±1° | +2° | −2° |
|---|---|---|---|
| Au | **0,6** | 4,6 | 1,8 |
| Ag (üçgen, [−1 −1 −1]'den 18 mrad) | **0,2** | 3,9 | 11,7 |
| FeOx (Fe2O3; en yakın zon **~300 mrad** uzakta!) | 12 | 8,4 | 0,5 |

**FeOx sonucu:**
- Hematitin |uvw| ≤ 3 zonları seyrek. Bu parçacıkta en yakını 17°.
- `align_general` artık **en çok 4°'lik adımlarla** gidiyor; her adımda recentre + desen + fit.
- **Senden ricam:** FeOx'ta arama aynı alandaki birkaç parçacık arasından seçebiliyorsa, sonuçta hangisi olduğu fark etmiyor. Burada asıl sorun hizalama süresi.

## 3. Koşu 1 tablon için
- **Au ve FeOx'ta found ✅** → bu ikisinde eksik olan yalnızca zon. Twin testinden sonra `align_zone_axis`'e bağlıyorum.
- **Toz:** found 0,29 (sınırda) ve MgO [001]'den 59 mrad. MgO küpü seçilirse `est_mgo001` ya da general yolu.

## Şu an üzerinde çalıştığım
1. **Recentre ofseti (A):** hipotez, görüntü modunda gizli ışın eğimi → −2 µm defokusta görüntü kayması Δf·θ (22 nm / 2 µm ≈ 11 mrad). `diag_defocus_shift.py` ile ölçüyorum. Doğruysa düzeltme `make_ref`/`recentre_ref`/`centre_on`'da. **Senin 660 kx'teki found merkezlemen de aynı sorundan etkilenebilir** (orada da defokuslu kare mi kullanılıyor?).
2. `test_general.py Au_on_holey_carbon 2026` twin'de.
3. needles verisi bitti (tüp/toz sonra).
