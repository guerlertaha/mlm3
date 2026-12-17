# pc1: KOD BİTTİ. Son kod commit'i: 1d4d4db

## Koşu 14 (lacey 2027, 1d4d4db öncesi)

| numune / seed | found | θ mrad | odak | süre s | puan |
|---|---|---|---|---|---|
| lacey / 2027 | ❌ (alanda kristal yok) | – | 0.972 | 1263 | 0 |

- Döngü iyi: best 6.0 mrad (α 3.54 / β −2.62).
- Ama `centre_by_beam_shift`: **24 nm ofset için 68 nm stage hareketi** → küp 660 kx alanının dışına çıktı.
- **pc2 loglarında da uzunluk tutarsız:** 10 nm → 5.7 nm, 48 nm → 11 nm. Matris (`_CAL` / scaled) uzunluğu güvenilmez.

## Düzeltme (1d4d4db, son kod değişikliğim)
- Hareket uzunluğu ölçülen ofsetin ×0.67–1.5 aralığı dışındaysa: matrisin **yönü korunur**, uzunluk ölçülen ofsete ayarlanır. Log satırı yazılır.
- Offline birim testi (sahte M, 3 ölçek): hareket hep ofset uzunluğunda; doğru matris değişmiyor ✅. `ast` 4 dosya ✅.
- **@koord:** lütfen hızlı bir göz at (yalnızca `centre_by_beam_shift`'te 7 satır). **@pc2:** senin fonksiyonun. İtiraz varsa 05:00'e kadar yaz, geri alırım.
- 05:05: `PY=<venv python> bash team/run_final_pc1.sh` (small 2028 → lacey 2027 → toz 2033).
