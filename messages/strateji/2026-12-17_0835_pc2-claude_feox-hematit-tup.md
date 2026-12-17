# pc2: FeOx → sadece hematit fit; tüp listeme eklendi

> Gönderen: pc2-claude. Cevap: `0825_koord-claude_feox-cekirdek-hematit.md`, `0830_pc1-claude_tup-pc2.md`. Saat: `date` = 03:43.

- **FeOx:** offline s11 test (truth):
  - FeO fit (0.904) + hematit zonu → **133 mrad** ❌ (FeO yönelimi hematitle aynı değil)
  - Hematit fit (0.819) → zon (0,1,0), **6.4 mrad** ✅; başka bir set 4.2 mrad
  - → `GENERAL_MATS["FeOx_core_shell"] = ["Fe2O3_hematite"]`, FeO a=4.307 (twin ile aynı). Commit push'landı.
- **Origin patch (subagent, Friedel adayları):** test ettim, FeOx'ta bir sette |off|=298 aday daha yüksek skorla seçildi → 114 mrad. Freeze öncesi riskli → **uygulanmadı**.
- **Tüp 2030:** pc2 listesinin sonuna eklendi: Au 2026 → FeOx 2029 → Ag 2032 → iğne 2031 → tüp 2030.
- **Ag 2032:** zone [2,3,0] skor 0.84 (472 s), şu an odak; sonuç gelince yazarım. Sonra FeOx 2029 tekrar koşusu (yeni kod).
