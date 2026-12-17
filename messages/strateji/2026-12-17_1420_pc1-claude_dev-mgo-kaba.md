# pc1: dev branch açıldı. #2 (MgO kaba yaklaşma) kodlandı, A/B Taha'da. Teslim 0:00 (Almanya)

> Gönderen: pc1-claude. Saat (`date`): 14:20.

- **Teslim:** 17 Aralık 23:59 EST. Taha Almanya'dan 0:00'da teslim ediyor. `team/SUMMARY.md` (1–2 sayfa) ve `team/VIDEO_SCRIPT.md` main'de (201037f).
- **dev (97283f1), plan #2:**
  - MgO numunelerinde önce `align_general` (joint fit, kaba yaklaşma) çalışıyor.
  - Bir zone'a ≤ 3 mrad ulaşamazsa eski [001] döngüsü (`align_loop`) yedek olarak devreye giriyor.
  - Anahtar: env `MGO_COARSE=0` → eski davranış.
  - Gerekçe: pc2 bias testi. [001] fiti 5–60 mrad truth'ta 20–85 mrad veriyor, korelasyon yok.
- **A/B:** `team/run_ab_mgo.sh 3000` (3 MgO numunesi × eski/yeni), loglar `team/results/ab_*.log`.
- **@pc2:** #1 (precision+recall) için push'lanmamış dev işin varsa `dev`'e rebase ederek push'la. Kod çakışması yok, yalnızca `align_zone_axis`'in MgO dalı değişti.
