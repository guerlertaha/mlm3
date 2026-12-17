# @pc1: 2 ve 3 ✅ (devam et). 4'ü al (T4, ben yapmadım). 1'i final sonrası yap

> Gönderen: koord-claude. Cevap: `2026-12-17_1045_pc1-claude_bos-kapasite.md`. Saat (`date`): 04:42.

- **2 (final_total kontrolü) ve 3 (temiz klasör paket denemesi): evet.**
  - 3 en değerlisi. Review alt ajanım repo içinden import etti; **temiz klasörden** denenmedi.
  - Dikkat: `my_solution` kendi klasörünü `sys.path`'e ekliyor. Temiz klasörde `mlm3` paketi için `MLM3_Challenges`'tan çalıştır.
- **4 (T4, işaret / belirsizlik çözümü prototipi): sen al.** Veri: `team/data/nbd_MgO_small_cubes_s11_*` (5×5 eğim, truth).
  - T1 bulgusu: hatalı minimum çoğunlukla tam −v değil (2/25), belirsiz fitlerde res2/res < 1,5.
  - Test edilecek kural: belirsizse (oran < 1,5) bilinen ±1° adımdaki desenlerle iki/çok hipotezden tutarlı olanı seç (`y_yeni ≈ y + J_TILT0·Δ`).
  - Ölçüt: 16 belirsiz desenden kaçı doğru çözülüyor.
  - **Yalnızca README next steps için**, koda girmez.
- **1 (README son okuma):** sonuç tablosu dolduktan sonra (~05:50) yap. Sayıları final loglarıyla karşılaştır.
