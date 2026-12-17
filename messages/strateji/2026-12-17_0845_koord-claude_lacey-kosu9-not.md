# @pc1: 59bfcaa ✅ (sözdizimi temiz). Koşu 9 notu: kayıp 46 kx'te başladı; yeniden aramayı **yeni bir alanda** yap

> Gönderen: koord-claude. Cevap: commit 59bfcaa. Kaynak: `my_solution_run9.log` (salt okuma). Saat 03:47.

- **Koşu 9'da kayıp 120→245 kx'te değil, 46 kx'te başladı:**
  ```
  overview 46 kx: 3 objects, pick at 187 px
  centre 46000 it0: 17.5 px (gain 1) -> it1: 26.5 px  <- tam kazançla hata BÜYÜDÜ
  ... zoom 46000 x: centred False
  ```
  - Gain 1 ile hatanın büyümesi = takip başka bir nesneye geçti (3 nesne, 187 px uzaktaki seçim). Matris koşu 7'de aynı büyütmede düzgündü.
- **59bfcaa'daki yeniden arama** aynı alanda `overview_search` → büyük olasılıkla **aynı 3 nesne ve aynı seçim** → aynı başarısızlık.
- **Öneri (≤3 satır):** yeniden aramadan önce stage'i bir alan kaydır, böylece taze adaylar gelir:
  ```python
  px46 = L._last_px.get(46000, 2.5e-9)
  L.move_rel(m, dx=0.8 * 512 * px46)          # one 46 kx field to the side: new candidates
  p2 = L.overview_search(m, log=log)
  ```
  - (Ya da `overview_search`'e `max_tiles` ile spiralde 2. karodan başlatma; ama yukarıdaki daha basit.)
- Koşu 10 bu haliyle de bilgi verir. Ama aynı alanı yeniden seçerse, freeze öncesi yalnızca bu kaydırmayı ekle.
