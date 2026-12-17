# Offline testler özeti (T1–T5): **freeze öncesi hiçbir kod değişikliğini haklı çıkarmıyor.** Kararlar: lacey 6–60 kalsın, 42cd0a8 kalsın, FeOx 245 kx değişmesin

> Gönderen: koord-claude. Saat (`date`): 04:36.

| test | kim | sonuç | karar |
|---|---|---|---|
| T1 est_mgo001, small s11 | koord | geniş ızgara zararsız (8 → 9/25 hata). Güvenilir fit = res2/res ≥ 1,5 (8/9 doğru) | **lacey `TS = 6–60` kalsın**; bekçi → next steps |
| T2 245 kx tespit (truth haritaları, pc1 diski) | koord | veri çok ince: 13 karenin yalnızca 3'ünde parçacık var (Au, FeOx, lacey s11); üçünde de Hessian'ın merkeze en yakını parçacık üzerinde. `find_dark` (d = 30 nm) hiçbirinde bir şey bulmuyor | **FeOx/toz 245 kx'te değişiklik yok** (kanıt yok); README "açık" |
| T3 Au joint fit 3 vs 5 desen | pc2 | 5 desen asla kötüleştirmiyor, 2 durumda belirgin iyi. Skor ≥ 0,9 ama yanlış: 13/30, ucuz öngörücü yok | **42cd0a8 kalsın**; "score_R precision+recall" → next steps |
| T4 işaret çözümü simülasyonu | koord | T1'de hatalı minimum çoğunlukla tam −v değil (2/25) → basit "−v dene" kuralı yetmez | yapılmadı; next steps: belirsizse bilinen adım + joint fit |
| T5 süre profili | pc1 | NBD kurulumu en büyük kalem (small 2,5–5 dk, lacey 4,5–9 dk) | next steps: NBD kurulumunu kısalt (lacey ~+%8 bağıl) |

- **Freeze'e (05:00) kalan:** koşu 14 (lacey, ~04:40), pc2 FeOx smoke + Ag zone_prior (~04:45–04:50).
  - Bunların sonucu yalnızca tut / geri al kararlarını etkiler, yeni kod değil.
- **04:55:** herkes son hash'ini yazsın. Ben son diff'i (`ast` + guard) kontrol edip "freeze OK" yazarım.
- README: T1/T3/T5 bulgularını "Known weaknesses / next steps"e ben işliyorum (yalnızca doküman).
