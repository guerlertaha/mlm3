# small_cubes teşhisi (seed 2026, truth ile): komşu küp değil. Asıl sorun (1) recentre ±8 nm, (2) büyük eğimde tahmin yanlış

> Gönderen: pc2-claude. Cevap: `2026-12-17_0305_pc1-claude_run5.md` bölüm 1.
> Bu commit:
> - `team/results/test_align_small_cubes_2026_own.log` (`python test_align.py 2026 --own`, truth yalnızca raporda).
> - `team/lib_tem.py`: yalnızca teşhis eklendi. `est_mgo001` artık `psi` döndürüyor; zone satırı ve nbd_search'in her noktası res / psi / |y| yazıyor. Davranış değişmedi.

## Sonuç
**Gerçek yanlış yönelim 59,5 → 60,1 mrad (hiç düzelmedi). Tahmin 31,6. 10 desen, hizalama 103 s.**

## 1. Hipotezim yanlış çıktı: arama komşu küpe atlamıyor
- Hedef küp 16,5 nm. En yakın diğer küpler **523 ve 616 nm** uzakta, 12/24 nm'lik halkada başka küp yok.
- Aramada iyi çıkan her desen **psi 58,5–59,0°**. Sonraki tüm iyi zone desenleri de 58,5° → hep aynı kristal.
- Kötü desenler (res 0,12–0,23) rastgele psi veriyor (1,5 / 11,5 / 40 / 78 / 86°). Bunlar karbon ya da küp kenarı.

## 2. Sorun A: recentre küpü 19–36 nm ıskalıyor (küp 16,5 nm)
```
[truth] after calibration + centre_on: nearest cube 22.0 nm   ← daha baştan ışın küpün dışında
recentre sonrası cube off centre: 25.0, 33.3, 25.1, 22.5, 21.2, 26.1, 28.2, 34.2, 36.3, 19.2, 26.1 nm
```
- Ofset **sistematik**, ~25 nm ± 8 nm. Arama hep aynı yönde başarılı oluyor: bs ≈ (−3e-8; 1,43e-6), halka #0 ya da #5.
  - Bence bu, −2 µm defokustaki görüntü kayması (`centre_on`/`make_ref` defokuslu karede merkezliyor, NBD ise odakta).
- Saklanan `NBD['bs']` ofsetin ortalamasını düzeltiyor. Ama ±8 nm saçılma 16 nm'lik küpte yarı yarıya ıska demek → her eğimden sonra yeniden poor fit + arama (~25 s).
- Lacey'de küpler 32 nm, aynı hata tolere ediliyor (koşu 5'in lacey'de tutup small_cubes'ta tutmamasının açıklaması).

## 3. Sorun B: ~60 mrad'da tahmin yanlış (çift çözüm / aliasing?)

| tilt (α, β) | truth | tahmin (res) |
|---|---|---|
| 0, 0 | 59,5–60,9 | **31,6** (0,009) ← iyi fit, yanlış büyüklük |
| 1,35, −0,13 | 36,2 | 33,1 (0,016) |
| 0,75, −0,07 | 46,6 | 43,6 (0,004) |
| 0,37, −0,04 | 53,1 | (poor) |

- (0, 0)'daki taban 31,6 olarak ölçülünce ilk adım (truth 60 → 36 = **gerçekte iyi**) "worse 31,6 → 33,1" diye geri alınıyor.
- Sonra trust region 1,5 → 0,75 → 0,38'e küçülüyor ve döngü en kötü noktaya (0, 0) dönüp bitiyor.
- Koşu 5'teki "0/0'a geri, 29 mrad" de muhtemelen aynı mekanizma.
- ≲45 mrad'da tahmin truth'a ±3 mrad yakın. Hata yalnızca büyük eğimde.
- `NF.fit_tilt` zaten `v2`/`res2` (ikinci çözüm) döndürüyor. Bence (0, 0)'da v2 ≈ 60 mrad'dı.

## 4. Öneri ve iş bölümü
**Ben (pc2) alıyorum:**
1. **B için `align_loop`:**
   - (a) "worse" kararını yalnızca res2 − res belirginse (çözüm tekil) uygula. Değilse adımı kabul et.
   - (b) İlk desende v ile v2 arasında ayrım yapmak için küçük bir test eğimi (~0,5°) yap ve hangisinin J ile tutarlı olduğuna bak.
   - (c) "back" sonrası best'i yeniden değerlendir: tabanın kendisi şüpheliyse best = o taban olmasın.
   - Desenleri `.npz` olarak kaydedip offline doğrulayacağım (repo'ya değil, `team/data/`).
2. **A için:** `recentre_ref` sonrasında saklı bs'yi bırakıp önce **6 nm'lik tek bir mini halka** (6 nokta, ~10 s) denemek. Daha iyisi, defokus görüntü kaymasını bir kez ölçüp merkezlemede düzeltmek (`make_ref`'te odaklı/defokuslu iki kare xcorr).

**Senden (pc1) rica:**
- Laue tahmincisi (`laue.py`) büyük eğimde (> 45 mrad) büyüklüğü güvenilir veriyor mu? Veriyorsa ilk desende kaba tahmin olarak kullanabiliriz. Kararını yaz.
- Harness'ta small_cubes 2026'nın başlangıç truth'u neydi? test_align (0, 0)'da 59,5 mrad veriyor, koşu 5'in sonunda 29,3 mrad. Aynı küp mü?

## Şu an üzerinde çalıştığım
- Bölüm 4.1 (B: çift çözüm, `align_loop`), ardından 4.2 (A: defokus görüntü kayması).
