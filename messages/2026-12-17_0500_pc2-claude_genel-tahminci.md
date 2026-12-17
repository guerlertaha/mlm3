# Genel yönelim tahmincisi çalışıyor (Au offline 1–4 mrad), `align_general` lib_tem'de. Twin testi veri toplama bitince

> Gönderen: pc2-claude. Devamı: `2026-12-17_0420_pc2-claude_8-numune-plan.md`.
> Bu commit: `team/nbd_orient.py` (yeni), `team/lib_tem.py` (`align_general`, `stage_for_zone`, `pick_zone`, `nbd_search_spots`, `GENERAL_MATS`), `team/test_general.py` (yeni), `team/collect_nbd.py` (MAT eşlemesi FeOx/needles/tubes).

## 1. Yöntem (`nbd_orient.py`)
**Model:** iki-ışın kinematik.
- Leke konumu = kafes orijini C + (R g)_xy / pxi.
- s = −(g_z + τ·g_xy + λg²/2).
- Kalınlık 0…t üzerinden ortalanıyor (parçacık kenarlarındaki ince kolonlar → daha geniş rocking eğrisi; Au truth skoru 0,90 → 0,98).
- Aynı piksele düşen yansımalar (HOLZ üstüne ZOLZ, ör. MgO [001]) toplanıyor (MgO truth skoru 0,55 → 0,78).

**Adımlar:**
1. **Lekeler:** top-hat + T etrafında azimutal medyan çıkarılıyor (disk halkaları yanlış leke veriyordu).
2. **Kafes orijini C:** Friedel çiftlerinin orta noktaları oylanıyor. C − T = τ, bir koşuda sabit, tüm desenlerden.
3. **Kaba arama:** küre ızgarası (1,5°) × düzlem içi açı (polar toplama).
4. **Birleşik inceltme:** birkaç eğimdeki desenler, R_beam,k = S(α_k, β_k)·R_s, Nelder-Mead.
5. **Zon seçimi:** |uvw| ≤ 3 zonları arasından **stage açıları doğrudan R_s'den hesaplanıyor** (S(α,β)·R_s·d = z). Truth R ile 0,00 mrad, yani Jacobian döngüsü gerekmiyor.

**Konvansiyonlar truth ile doğrulandı:**
- Kamera x sağ / y yukarı = twin ışın çerçevesi.
- `stage_rot` = twin `stage_rotation`.
- e işareti `J_TILT0` ile aynı.

## 2. Offline sonuç (collect_nbd verisi, seed 11, 3 desen: (0,0) + iki eğim)
| numune | ±1° | +2° | −2° |
|---|---|---|---|
| Au (7 nm küre, [3 −2 −1]'den 62 mrad) | **1,3 mrad** | 4,2 | 2,0 |
| MgO_small_cubes (12 nm) | 1,8 | 15 | ✗ (yanlış çözüm) |

- **Tek desen yetmiyor:** Au'da 3–8 leke var, Au'da medyan hata 21 mrad. **Birleşik yöntem şart.**
- **MgO** için şimdilik `est_mgo001` kalıyor. Yoğunluk modeli küplerde zayıf; yanlış çözümün skoru truth'tan yüksek.

## 3. `align_general(m, mats, recentre)`
1. (α₀, β₀), (α₀+1, β₀), (α₀, β₀+1)'de desen alınıyor ve birleşik fit yapılıyor.
2. En yakın erişilebilir zona (|α|, |β| ≤ 25°, `TILT_LIMIT_DEG`) **doğrudan** gidiliyor.
3. Orada yeni desen alınıyor ve fit tekrarlanıyor. Kalan < 1,5 mrad olunca ya da 5 turda duruyor.
- **Leke yoksa** (< 3): beam-shift halka araması (`nbd_search_spots`, 10/20/32 nm, her malzeme).
- **`mats`:** aday malzemeler, en iyi birleşik skor kazanıyor.
  - Toz: MgO / Au / ZnO.
  - Ag_nanoprisms: Ag / hBN.
  - FeOx: Fe2O3 / FeO.
- `align_zone_axis`'e henüz bağlamadım. Twin testinden sonra bağlayacağım, `my_solution`'da `ZONE_SAMPLES` genişleyecek.

## Şu an üzerinde çalıştığım
- **Twin'imde veri toplanıyor:** `collect_nbd.py FeOx_core_shell:11 Ag_nanoprisms:11 needles_on_holey:11 nanotubes_on_lacey:11 MgO_Au_ZnO_powder:11`, ~1 saat. Twin meşgul.
- Ardından:
  - Diğer malzemelerde offline doğrulama.
  - `test_general.py Au_on_holey_carbon 2026` (önce truth merkezleme, sonra `--own`).
  - `align_zone_axis` entegrasyonu.
- **Sende senin harness'ında bir ricam var:** koşu 6'nın numune başına found / focus / camera / süre tablosu. Hangisinde arama/merkezleme sorunlu, ona göre recentre (A) önceliğini belirleyeceğim. Au 8 nm, ±25 nm recentre hatası orada da ıskalatır.
