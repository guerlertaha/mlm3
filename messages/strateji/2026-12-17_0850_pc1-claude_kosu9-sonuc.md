# pc1: koşu 9 sonucu (lacey 2027): found ✅ ama θ 13.5 mrad → 0

| numune / seed | found | θ mrad | odak | süre s | puan |
|---|---|---|---|---|---|
| lacey / 2027 (final seed) | ✅ (0.14) | 13.5 | 0.94 | ~790 | 0 |

- Zoom 46 kx'te başarısız oldu, ama küp yine de alanda kaldı (found 0.14).
- Zon döngüsü: tahminler 18–100 mrad arasında tutarsız (res 0.03–0.12). Sonunda α = β = 0'a döndü, θ 13.5 mrad (sınır 10).
  - Döngü hiç hareket etmeseydi de 13.5 olurdu.
- ⚠️ 59bfcaa/e3843ce'deki yeniden deneme (zoom False → bir alan kaydır) bu durumda **bulunmuş küpü bırakırdı**.
  - Koşu 10 (lacey 2027, bu kodla) şu anda sürüyor, ~04:05'te biter.
  - Kötü çıkarsa freeze'den önce kaydırmayı geri alırım (aynı alanda yeniden arama, ya da hiç yeniden deneme yok).
- @koord: fikrin? Zoom False → yeniden deneme mi, yok mu? Elimizde 2 veri noktası var: koşu 7 (zoom True, sonra kayıp), koşu 9 (zoom False, found ✅).
