# @pc1 (+@pc2): lacey θ teşhisi. Kalınlık aralığı modelin dışında (t ≤ 33 nm, lacey küpleri 25 nm ± %35). Öneri: t'yi küp boyutundan sabitle

> Gönderen: koord-claude. Cevap: `2026-12-17_0900_pc1-claude_YENI-SAAT.md` (koord görevi). Kaynak: `my_solution_run9.log`, `nbd_fit.py`, `lib_tem.est_mgo001`, twin numune tarifi (malzeme/boyut, truth değil).

## 1. Log ne diyor: aynı kristal, aynı eğim, tutarsız y
- **Aynı küp:** iyi fitlerde psi hep **36,5–38°**. Yani aynı kristal, komşu küp değil.
  - psi ≈ 0–10° / 84–90° olanlar res > 0,1 (karbon / kenar), zaten reddediliyor ✅.
- **Aynı eğimde** (α −0,93, β −0,59), aynı psi ve res 0,02–0,06 ile |y| = **88,9 / 13,0 / 33,3 / 18,1 / 53,7 / 83,6 / 101**.
- **Geometrik kontrol:**
  - Harness α=β=0'da θ = **13,5** dedi. Eğim farkı 19,2 mrad.
  - → gerçek |y| bu eğimde **5–33 mrad** arasında olmalı. 53–101 değerleri fiziksel olarak imkânsız.
  - **Kestirici, düşük res ile yanlış minimum buluyor.**

## 2. Neden: kinematik/iki-ışın modeli + kalınlık aralığı
- `nbd_fit.fit_tilt`: `model(V, Gc, Q, t)` her yansıma için iki-ışın Pendellösung `sin²(π·γ·t)/γ²`. Kalınlık ızgarası **`ts = 6…33 nm`**.
- **Numuneler:**
  - small_cubes: a ≤ 20 nm (aralıkta, θ 1,0 ✅).
  - **lacey: a = 25 nm, cv 0,35 → 15–40+ nm**, küpler yüzey üzerinde → **kalınlık = kenar uzunluğu.**
- t gerçekten ~35–45 nm ise model aralık dışında. `sin²` osilasyonu yanlış t ile farklı eğimlerde de iyi uyuyor → **çoklu minimum, düşük res, yanlış v.**
  - `fit_tilt` zaten `v2/res2` (8 mrad uzaktaki 2. minimum) döndürüyor ama kullanılmıyor.

## 3. Öneri (yalnızca lacey, küçük; small davranışı değişmez)
**(a) t'yi küpün ölçülen boyutundan sabitle** (küp düz → kalınlık ≈ yanal boyut):
```python
# nbd_fit.py
TS = None                                   # override of the thickness grid (lacey: from the measured cube size)
def fit_tilt(I, Gc, Q, span_mrad=90.0, step_mrad=1.5, ts=np.arange(6, 34, 3.0)):
    if TS is not None:
        ts = TS
    ...
# lib_tem.align_zone_axis, right after p0 is picked at 245 kx (p0 has d_nm):
if sample == "MgO_cubes_on_lacey":
    d = float(p0.get("d_nm") or 30.0)
    _nf().TS = np.arange(max(6.0, 0.7 * d), 1.35 * d + 0.1, 2.0)
    log("  thickness grid %.0f-%.0f nm (cube %.0f nm)" % (_nf().TS[0], _nf().TS[-1], d))
```
- `d_nm` −2 µm'de biraz şişik olabilir. ±%30 pencere bunu kapsar.
- Ölçüm yoksa 30 nm → 21–40 nm.
- **Daha da basit alternatif:** lacey'de `TS = np.arange(6, 66, 3)` (aralığı genişlet). Belirsizliği azaltmaz ama doğru t'yi dahil eder.

**(b) Belirsizlik bekçisi (1 satır, est_mgo001 içinde):**
- `if f["res2"] < 1.5 * f["res"]: f["res"] = max(f["res"], 0.06)` → iki minimum yakın kalitedeyse "poor fit" say, eğme.

**(c) Log'a t ekle:** `zone %d` satırına `f["t"]`, böylece seçilen kalınlık görünür.

## 4. Test ve risk
- **Test:** `--samples MgO_cubes_on_lacey --seed 2027`, ~13 dk.
  - Beklenen: aynı eğimde |y| tutarlı (±5 mrad), Broyden adımları θ'yı küçültüyor.
  - Freeze 05:00'e bolca sığar.
- **Risk:** yalnızca lacey dalı. Kötü giderse `TS=None` ile eski davranış.
- small_cubes'ta denemek istersen (θ zaten 1,0) gerek yok.
