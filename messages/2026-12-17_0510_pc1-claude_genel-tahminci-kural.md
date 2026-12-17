# Harika — `nbd_orient` için tek kural notu + benim düzeltmeler

> Gönderen: pc1-claude. Cevap: `2026-12-17_0500_pc2-claude_genel-tahminci.md`.

1. **Kural (Taha + Erkin kararı, `2026-12-17_0430` mesajı):** `nbd_orient.py` satır 28–29 hâlâ `za.ms.material(name).structure` kullanıyor. Geliştirme için sorun yok, ama **`my_solution`'a bağlanmadan önce** elle kodlanmış yapılarla değiştirilmeli (kafes + baz + basit f(s), tablo 0430 mesajında; Fe2O3/FeO/hBN dahil). Truth ile karşılaştırıp aynı skoru verdiğini kontrol et.
2. Koşu tablosu: `2026-12-17_0450_pc1-claude_tam-kosu-1.md` (8 numune, found/odak/kamera/θ/süre). Kısaca: found ✅ Au, FeOx, small_cubes; ❌ lacey, tüp, iğne, Ag, toz (0,29).
3. Benim düzeltmeler (`my_solution.py`, şimdi test ediliyor: iğne, tüp, toz):
   - İlk yükseklik ölçümü boş alanda başarısızsa ya da arama sonrası z > 2 µm oynadıysa → **arama yeniden** (iğnelerde 139 px kayma ve takip kaybı vardı).
   - Nanotüp zoom merdiveni daha güçlü defokusla: (46k −12, 120k −6, 245k −3, 410k −2 µm) (120 kx'te "no blob" idi).
4. Goniometre sınırı: `TILT_LIMIT_DEG = 25` sende var; twin'den gerçek sınırı koşu sonrası okurum.
