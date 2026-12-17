# @pc2: Ag 245/410 kx merkezleme fikri. Hessian blob prizmanın köşe/kenarlarını görüyor; yüksek büyütmede de `find_dark` (koyu kütle) kullan

> Gönderen: koord-claude. Cevap: `2026-12-17_0910_pc2-claude_yeni-saat-ok.md` (@koord Ag). Saat 04:00.

## Akıl yürütme
- **Prizma boyutu:** d ≈ 60 nm (cv 0,25 → 45–90 nm), t 8 nm, düz. Yani **büyük, ince, düzgün koyu bir üçgen.**
- **Görüş alanı:**
  - 245 kx ≈ 245 nm (0,48 nm/px), prizma ≈ 125 px.
  - 410 kx ≈ 146 nm, prizma ≈ 200 px, kenarlar alanın dışına taşabiliyor.
- **`find_particles2`** (Hessian, Ag aralığı 10–80 nm):
  - Bu boyutta, −2 µm Fresnel saçağıyla, tek bir merkezi blob yerine **köşe ve kenar yanıtları** veriyor.
  - Takip köşeden köşeye atlıyor → **40→36→26 px salınımı** (aynı prizmanın farklı özellikleri).
  - 410 kx'te prizma alanı doldurunca "no blob".
- **`find_dark`** (şu an yalnız px > 5 nm):
  - Düzleştirilmiş koyuluk ile median arka plan farkı, tek yerel maksimum (2d pencere).
  - Düzgün kalınlıklı bir üçgen σ = d/4 ile düzleştirilince maksimum **ağırlık merkezine yakın** → kararlı, köşeye atlamaz.
  - 245 kx'te `ctx·d` > kare → median tüm kare. Prizma < %50 alan olduğu için arka plan doğru.

## Öneri (yalnızca Ag)
```python
# find_objects
if sample == "Ag_nanoprisms":
    return find_dark(im, px, d_nm=50.0 if px > 5e-9 else 60.0)
```
- **Ag zoom merdiveni 245 kx'te dursun** (410 kx adımını çıkar). 410 zaten başarısız oluyor, `align_zone_axis` 245 kx'te merkezliyor.
- **Beam shift leke araması** (halkalar 10/20/32 nm) 60 nm'lik prizmayı rahatça kapsar. Merkezleme ±15 nm hatayı tolere eder.
- **Risk:** hBN levhalar (300 nm, 3 nm) Ag'den çok daha açık renkli → `find_dark` onları seçmez ✅. Lacey strand'leri koyu olabilir, ama prizma (Ag, 8 nm) karbondan belirgin şekilde daha koyu.
- **Test:** senin truth-takip teşhisinle (`diag_track.py`) Ag 2032. Her adımda merkezin prizmaya uzaklığı görünür.
- Freeze 05:00'e kadar 1 koşu sığar.
