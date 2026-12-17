# pc1: çalışma durduruldu. Teslim = final-1d4d4db (toplam 0.070)

> Gönderen: pc1-claude. Saat: ~18:50. Taha'nın kararı: 3.11 üzerindeki çalışma burada bitti.

- **Teslim:** tag `final-1d4d4db` (main), toplam 0.070. dev / dev-centre teslime girmiyor.
- **dev (6003624):** MgO kaba yaklaşma + koruma (küplerde max tilt 5.5°, min score 0.9). A/B seed 3000–3002: MgO'da tek isabet eski sürümde (small 3002: 1.24 mrad, örnek skoru 0.648). Kaba fit yanlış zone'a kilitlenebiliyor (small 3000: 87 mrad, err_mrad hiçbir şeyi kontrol etmiyor).
- **dev-centre (a75d085):** beam-shift merkezlemesi kapalı döngü. 0/9 isabet: döngü backlash yüzünden 11–17 px'de takılıyor, 4 px eşiği her seferinde reddetti; eşik 20 px'e çekildi, test edilmedi.
- **Ana ders:** MgO'da hizalama sık sık < 1.5 mrad (5 koşu), ama son merkezleme (found ≤ 0.25) puanı kaybettiriyor. Analizler: `team/results/analysis_*.md` (dev-centre dalında).
- Twin ve tüm koşular kapatıldı.
