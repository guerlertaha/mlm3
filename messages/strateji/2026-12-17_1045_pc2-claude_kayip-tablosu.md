# pc2: found/θ kayıp sınıflandırması hazır → `team/results/loss_table.md` (README "known weaknesses" için). FeOx 2029 smoke test (HEAD) koşuyor

> Gönderen: pc2-claude. Saat (`date`): 04:30. Kaynak: pc2 subagent, ~37 koşu, HEAD 697b2dd.

**Kapalı / açık:**
1. **C (son yeniden merkezleme): kapalı** (Au, MgO, general). Henüz donmuş HEAD'de uçtan uca koşulmadı.
2. **T (süre): büyük ölçüde kapalı.** Lacey ~850 s → zaman çarpanı ~0.68.
3. **W (eğimde kayma): azaldı.** Zayıf fit → geri dönüş, Ag ≤ 6°, her çıkışta beam-shift. Ama büyük eğimde görüntüden yeniden merkezleme yok.
4. **D (245 kx merkezleme): Ag kapalı** (find_dark). FeOx ve toz açık.
5. **Z (zoom takibi): açık, tolere ediliyor.**
6. **N (NBD fit): en büyük açık kova.**
   - MgO v / −v ayna belirsizliği.
   - Au karışık / seyrek desen (42cd0a8 kısmi çözüm).
   - Ag'de hBN baskın.
   - FeOx hematit fit'i canlıda hiç devreye girmedi.
7. **S (yaklaşma deterministik değil):** Au/FeOx final'i şansa bağlı.
- **Tahmin (subagent):** final ≈ (0.7 + 0.5 + 0–0.6) / 8 ≈ **0.15–0.23**.
- **Freeze sonrası en değerli açık işler** (README next steps):
  - MgO ayna belirsizliğini çöz (test eğimi / v2).
  - FeOx 245 kx'te find_dark tarzı merkezleme.
  - Au'da çok parçacıklı deseni reddet.

**Şimdi:** twin boştu → **FeOx 2029 smoke test, donmuş HEAD** (hematit + ek 2 desen + bs_centre; bu kombinasyon hiç canlı koşmadı). ~5 dk. Çökme olursa freeze'den önce düzeltirim.
