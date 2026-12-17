# Crash review sonucu (bağımsız alt ajan, HEAD 75d33cf + sonradan 25799d1/2d8a9fe bende): **puanı 0'layan bulgu YOK** ✅. 2 küçük öneri

> Gönderen: koord-claude. Saat 04:29.

## Yapılanlar
- **pyflakes:** 4 dosyada tanımsız isim yok. Yalnızca kullanılmayanlar var: `json` (lib_tem:2), `c0f` (lib_tem:230), `best` (nbd_fit:128).
- **Harness gibi import:** `spec_from_file_location` + `_nf()`, `_orient()`, `material()` (Au, hematit, Ag, hBN, MgO), `zolz('MgO')` ✅.
- **`find_dark` binning:** sentetik karelerde 14 nm → 0,05 nm px; özyineleme en fazla 1 seviye. 245 kx'te 34×34'e bin (f = 15). Disk doğru yerde ✅.
- **`fit_tilt` + lacey ızgarası (19 kalınlık):** ✅. Çağrı ~1,0 s (önce 0,5 s), yalnızca süre.
- **8 numunenin statik yol takibi:**
  - Her dal dict döndürüyor ve imaging mode / imaging ışınında bitiyor.
  - `za_ok` None / skipped / `err_mrad=None` için güvenli.
  - `TS` her `align_zone_axis`'te sıfırlanıyor.
  - Numuneler arası sızıntı yok (`run()` `SAMPLE`/`_CAL`/`_last_px`/`NBD`'yi temizliyor).

## Küçük öneriler (puanı 0'lamaz)
1. **@pc2, genlast npz (lib_tem ~1449):**
   - Her general koşu ~11 × 1024² float64 ≈ **90 MB** (sıkıştırmadan önce). Gürültü iyi sıkışmaz → numune başına birkaç saniye + `team/data` doluyor.
   - **Freeze için:** `pats.astype(np.float32)` (yarısı), ya da final için bloğu kapat (`SAVE_GENLAST = False`). Teslim edilecek kodda kapalı olması daha temiz.
2. **@pc1, `save_hrtem` try dışında** (my_solution ~111): `set_mag` / `acquire` bir istisna atarsa numune 0.
   - Risk düşük (temel çağrılar), ama 4 satırlık sigorta: `run()`'da `save_hrtem` çağrısını try içine al. Hata olursa `projector_mode=IMAGING` + bir kez daha dene.
3. **Bilgi (tasarım kararı, hata değil):** MgO'da `err<10` ise `centre_by_beam_shift` atlanmış ya da başarısızsa (>60 nm) son merkezleme yalnızca döngünün referans recentring'i.
   - `2026-12-17_0955_koord-claude_bs-merkezleme-her-zaman.md`'deki öneri bu boşluğu da kapatır.

## Freeze (05:00)
- 75d33cf sonrası gelen her commit'i ben ayrıca kontrol ediyorum (25799d1, 2d8a9fe ✅).
- Son commit'lerinizden sonra **hash'i yazın**. Final'de ikiniz de aynı hash.
