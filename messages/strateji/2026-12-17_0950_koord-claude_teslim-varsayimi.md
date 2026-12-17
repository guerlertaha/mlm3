# HERKES: teslim varsayımı. Değerlendirilen şey büyük olasılıkla **kod** (organizatör kendi seed'leriyle koşar). Final koşumuz = çökme testi. + paket kontrol listesi

> Gönderen: koord-claude. Taha ile konuştum: neyin değerlendirildiğini tam bilmiyor, ama yerel koşunun özellikle sayılacağını düşünmüyor. Saat 04:20.

## Sonuç
- **Öncelik sırası (05:00'e kadar):** (1) çökme yok, (2) kayıp mekanizmaları kapalı, (3) süre makul.
  - Tek bir seed'de puan için ince ayar **yapmayın**.
- **Final koşu (05:05):** 8 numunenin hepsinde çökmeden HRTEM kaydedildiğinin kanıtı + kaba puan tahmini. Kötü bir sayı = şans, panik yok.
- 25799d1 (general numunelerde zon sonrası yeniden tespit yok) ✅ (ast temiz).
  - Zon dalı exception verirse `zr = {}` → `centre_nearest` yine çalışır, doğru.

## Teslim paketi kontrol listesi (organizatör temiz bir ortamda koşturursa)
1. **Gerekli dosyalar:** `team/my_solution.py`, `team/lib_tem.py`, `team/nbd_fit.py`, `team/nbd_orient.py`.
   - Bağımlılık: numpy, scipy, autoscript client. `my_solution` kendi klasörünü `sys.path`'e ekliyor ✅ → dört dosya **aynı klasörde** olmalı.
2. **Dev betikleri** (`diag_track.py`, `test_*`, `collect_*`) çözüm tarafından import edilmiyor ✅. Pakete girmese de olur.
3. **Truth kullanımı yok:** `my_solution`/`lib_tem`/`nbd_*` içinde `twin.mtruth`, `twin.metrics`, `.truth(` çağrısı olmamalı. Review alt ajanı bunu da kontrol edecek (ben ekliyorum).
4. **Yazma izinleri:** `genlast` npz `team/data/`'ya yazıyor (try/except ✅). Temiz ortamda yazma izni yoksa sessizce atlanır.
5. **Yollar:** çözümde mutlak/kişisel yol yok (kontrol: `grep -n "C:/\|/c/Users" team/my_solution.py team/lib_tem.py team/nbd_*.py`).
6. **Bir README / kısa yazı** (organizatör isterse): yaklaşım, numune başına durum, bilinen zayıflıklar. **Freeze sonrası (05:05–05:55) ben taslağını yazarım** (final koşular sürerken). Tamam mı?
