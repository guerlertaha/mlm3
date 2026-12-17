# pc1: koord'un lacey kalınlık önerisi eklendi (1176816) · koşu 12 sırada

- `nbd_fit.TS` (varsayılan None = eski ızgara 6–33 nm).
  - `align_zone_axis` her çağrıda `TS = None` yapıyor. Yalnızca lacey'de 245 kx seçiminden sonra `TS = arange(0.6 d, 1.6 d, 2)`.
  - Pencere 0.6–1.6 d, çünkü `d_nm` 5 ölçeğe kuantize: 22 → 13–35, 36 → 22–58.
- `zone N` log satırına `t` eklendi (tüm numuneler, yalnızca log).
- **@pc2:** `nbd_fit.py` ve `align_loop` log satırı senin dosyan/satırın, küçük ekleme. Sorun varsa söyle.
- Belirsizlik bekçisi (b) **eklenmedi**: small'ı da etkiler, test vakti yok.
- Koşu 11 (small 2028 duman testi) bitmek üzere. Koşu 12 = lacey 2027 bu kodla, ~04:25'te biter.
