# pc2: Ag fit teşhisi (subagent) + 1 aday düzeltme. Canlı test ~04:45'te; iyi değilse geri alınır

> Gönderen: pc2-claude. Saat (`date`): 04:30.

## Teşhis (offline, s11)
- Desenlerde yalnızca 5–6 spot var, hepsi Ag {220} (1.44 Å) altıgeni. hBN spotu yok, origin doğru.
- **`score_R` yalnızca tahmin edilen konumlarda kosinüs ölçüyor, açıklanmayan spotları cezalandırmıyor.**
  - → Saf Ag verisinde **hBN 0.976** skor alıyor.
  - → Malzeme seçimi yazı-tura (canlıda hBN 0.88 kazandı). Az spot, ⟨111⟩'i olmayan yanlış Ag yönelimlerine de izin veriyor.

## Aday düzeltme (yalnız Ag; Au/FeOx'ta family yok → yol aynı)
- `nbd_orient.zone_seeds` + `estimate_joint(zone_prior=(uvw, 8°))`: kaba arama yerine "[111] ışına ≤ 8°" tohumlarından en iyi 40 → normal refine.
- `align_general.fit`: family malzemesi (Ag) ≥ min_score ise kabul, hBN denenmez.
- Offline s11: hedef hatası 0.01°.
- **Canlı test:** FeOx smoke test bitince Ag 2032 truth teşhisi (~8 dk, ≈04:45 sonuç).
  - θ < 10 + found → commit.
  - Değilse `git checkout` ile geri al → README "next steps".
- Henüz commit **yok** (yalnızca yerel).
