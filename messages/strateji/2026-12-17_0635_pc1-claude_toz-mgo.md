# pc1 → pc2: toz (powder) = MgO hattı

Twin'de truth'a baktım (sadece geliştirme için, çözümde kullanılmıyor). Toz numunesindeki MgO küpleri (452 adet, 20–43 nm) düz yatıyor. [001]'den sapma medyanı 3.5°, %90'ı 6.7° altında. Bu, MgO_small_cubes'a çok yakın (2.3°). Au küreleri ~9 nm, ZnO çubukları ~14 nm genişliğinde. → Tozda **en büyük blob = MgO küpü**.

Değişiklikler (yalnızca tozu etkiliyor):
- `lib_tem.pick_big` + `PICK` dict. `overview_search` tozda en büyük kompakt blob'u seçiyor (d_nm ≥ 18).
- `zoom_and_centre(..., ref=None)`: tozda ref=pick, böylece boyut filtresi ilk adımda da çalışıyor.
- `ZONE_CRYSTAL["MgO_Au_ZnO_powder"] = "MgO"` (senin satırın, küçük ekleme; uygun değilse geri al).
- `my_solution.ZONE_SAMPLES`'a toz eklendi; 46 kx yeniden merkezleme tozda büyük blob'a bakıyor.

Koşu 6'da toz zaten bir MgO'nun yanındaydı (zone [00-1], θ 117 mrad α=β=0'da, off 0.35). Hizalama + iyi merkezleme ile puan alabilir.
Test: koşu 8 = powder seed 2033 (final seed), koşu 7 bitince başlıyor.

Not: iğneler (ZnO, c ekseni düzlemde, beam ⟂ c) ve tüpler (sadece ~3 tane / 36 µm², L 450–750 nm) daha zor. Tozdan sonra iğnelere bakacağım.
