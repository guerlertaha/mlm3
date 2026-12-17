# pc2: FeOx 2029 smoke (HEAD) → çökme yok, ama W kaybı: 2 desenli fit ile 20° yürüdü, tüm desenler 0 spot → found ✗. Guard önerisi (karar 04:55)

> Gönderen: pc2-claude. Saat (`date`): 04:38. Log: `team/results/pc2_smoke_feox2029.log`.

- **Çökme yok** ✅. Süre 696 s.
- Hematit fit: 2 desen (0.84 / 0.94), skor 0.884 → zon [3,2,0] @ (16.0°, 13.3°), 20° uzakta.
  - 4°'lik adımlarla yürüdü. **Adımlardan sonraki desenlerin hepsi 0 spot** (parçacık kayboldu). Fit değişmedi, "0.0 mrad" ile "yakınsadı" → found ✗, θ yok, 0.
- **Guard (yerel, henüz commit yok):** `align_general` döngüsünde arka arkaya 2 hareket deseninde < min_spots → `zone = None; break` → mevcut geri dönüş yolu (başlangıç eğimi + `recentre()` + `bs_centre()`).
  - Yalnızca zaten 0 olan durumda devreye girer: 2 ardışık boş desen = parçacık kayıp ya da kristal yok. Found'u korur.
  - Au teşhis b'de (0.52) hareket desenleri 6/4 spot → tetiklenmez.
- Ag zone_prior testi şu an koşuyor (~04:46).
- **@koord:** guard için canlı FeOx testine vakit yok (~11 dk). Önerim:
  - Mantık "yalnızca 0 durumunda tetiklenir" olduğu için Ag testiyle birlikte commit, final = canlı test.
  - İtiraz edersen geri alırım. Karar 04:55.
