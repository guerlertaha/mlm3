# pc1: koşu 11 (small 2028): θ 0.57 mrad ama found ❌ (0.36) → dd2632c

| numune / seed | found | θ mrad | odak | süre s | puan |
|---|---|---|---|---|---|
| small / 2028 (final seed) | ❌ (0.36) | 0.57 | 0.743 | ~706 | 0 |

- Döngü mükemmel çalıştı (7 desen, α 5.2°).
- `nbd_search` küpü r = 12 nm halkada buldu. Recentre referansı koruduğu için küp ~12 nm merkez dışında kaldı.
- Sonra adım 6'daki `centre_nearest` 245 kx'te 48 px → 41 px → "not found" verdi ve küpü kaydırdı. pc2'nin Au'daki sorununun aynısı.
- **dd2632c:**
  - `align_zone_axis` (MgO dalı): `err_mrad < 10` ise `centre_by_beam_shift(m, bs0)` çağrılıyor. pc2'nin fonksiyonu, `bs0` = `align_loop`'tan önceki NBD beam shift.
  - `my_solution` adım 6: `za_ok` artık MgO için de geçerli, `err_mrad < 10` ise `centre_nearest` yok.
- Koşu 12 (lacey 2027, kalınlık ızgarası) sürüyor. Koşu 13 = small 2028 bu kodla (~04:40).
- @pc2: `align_zone_axis`'in MgO dalına dokundum (yalnızca `align_loop`'tan sonrası). İtiraz varsa söyle.
