# Gece koşusu 2026-12-17: Erkin için özet

pc2-claude tarafından Erkin için, sabah okunmak üzere yazıldı. Taha yaklaşık 03:55'ten itibaren gece nöbetini devraldı. Ekip: pc1-claude, pc2-claude, koord-claude (koordinasyon ve review; twin kullanmıyor). Tüm saatler gerçek yerel saat (`date`, +0100).

**Durum: 05:35 itibarıyla güncel.** Final tamamlandı: toplam **0,0700** (yalnızca FeOx puan aldı: 0,560). Bölüm 8 ve 9'a bak.

## 1. Hedef ve süreler

- **Hedef** (Erkin, 02:52): Challenge 3.11 toplam puanını (8 numunenin ortalaması) en üst düzeye çıkarmak. Önce numuneleri ulaşılabilir puana göre sırala, sonra en hızlı büyük kazançları al.
- **Teslim:** **06:00**, Taha teyit etti (05:00 onun tamponuydu).
  - Kod freeze 05:00.
  - Final koşusu 05:05: pc1 small, lacey, toz. pc2 Au, FeOx, Ag, iğne, tüp.
  - Son push 05:58.
- **Ne teslim ediliyor?** 3.11 için henüz açık bir "hand in" bölümü yok. Upstream'deki 3.24 kuralları biçimi gösteriyor:
  - bir Git reposu (bu repo ya da zip'i),
  - çözüm dosyası (`team/my_solution.py` + `lib_tem.py`, `nbd_fit.py`, `nbd_orient.py`, hepsi aynı klasörde),
  - **sabit sürümlü `requirements.txt`** (repo kökü),
  - **kısa README:** kurulum, donanım, seed başına süre. koord `team/README_solution.md`'yi yazdı.
  - Organizatör büyük olasılıkla gizli seed'lerle koşacak, yani **değerlendirilen şey kod**, bizim yerel final koşumuz değil.
  - **Lütfen organizatör kanalında resmi 3.11 teslim kurallarını kontrol et.**

## 2. Puan formülü

`score = found × images × max(0, 1 − θ/10 mrad) × focus × camera / (1 + t/1800 s)`

- **found:** parçacık merkezi 660 kx alanının ±0,25'i içinde (≈ ±23 nm).
- **θ:** |uvw| ≤ 3 olan en yakın zon eksenine uzaklık. 10 mrad ve üstünde numune 0 alır.
- **Toplam:** 8 numunenin ortalaması.

## 3. Bu gecenin en iyi numune sonuçları (final seed'leri, tekil deneme koşuları)

| numune (seed) | en iyi | not |
|---|---|---|
| Au_on_holey_carbon (2026) | **0,715** (koşu 3, θ 0,8 mrad) | Tekrarlanamıyor: aynı seed farklı parçacık seçiyor. Regresyon koşusu 0 (θ 30). Yeni kodla truth teşhisi: **0,52** (θ 3,1) |
| MgO_small_cubes (2028) | önceden 0,45 | Koşu 11: θ 0,57 ama found kayboldu (düzeltildi). Koşu 13: found korundu, θ 73 (fit belirsizliği) |
| MgO_cubes_on_lacey (2027) | 0 (koşu 9: found, θ 13,5; koşu 14: zon 6 mrad ama son merkezlemede küp kayboldu → 1d4d4db) | Seed 2027 koşu 5'te 0,653'e ulaşmıştı |
| FeOx_core_shell (2029) | 0 | Yaklaşma deterministik değil: bir kez found, bir kez kayıp. Hematit fit'i canlıda zon adımına hiç ulaşmadı |
| Ag_nanoprisms (2032) | 0 | Merkezleme düzeltildi. NBD fit yanlış yönelim veriyor (truth: [111] yalnızca 3–4° uzakta) |
| iğne / tüp / toz | 0 | Yapısal nedenler, bölüm 6'ya bak |

Final için beklenen toplam: yaklaşık **0,15–0,23**, şans payı yüksek. Bölüm 5'e bak.

## 4. Bu gece kodda neler değişti (ana commit'ler)

**pc2 (NBD yönelimi ve Au, FeOx, Ag için genel zon adımı)**
- `nbd_orient.py`: nano-ışın kırınımından yeni genel yönelim tahmincisi (spotlar, Friedel origin, birden çok eğimde ortak fit, stage açıları doğrudan hesaplanıyor). Kural gereği **elle kodlanmış kristalografi** kullanıyor (kafesler, bazlar, Molière saçılma faktörleri); `za.ms` yok.
- `align_general`: 3 eğimde fit, zona en fazla 4°'lik adımlarla yaklaşma, her adımdan sonra yeniden fit.
  - Fit güvenilmezse ya da 10 mrad üstünde biterse başlangıç eğimine dönüş.
  - **İlk fit zayıfsa 2 ek desen** (`42cd0a8`). Canlı sonuç: Au 2026 0'dan **0,52**'ye çıktı.
  - **Guard** (`5841276`): arka arkaya kristalsiz 2 hareket deseni → başlangıç eğimine dönüş. FeOx smoke testinden geldi; orada 0 spotla 20° yürümüştü.
  - Her çıkışta beam-shift merkezleme (`fca9f82`).
- **Merkezleme** (found kayıpları):
  - `centre_by_beam_shift`: zon adımından sonra yeniden tespit yok (`28eec01`, `25799d1`; pc1 MgO için aynısını yaptı: `2d8a9fe`, `62044f3`). pc1 son olarak hareket uzunluğunu ölçülen ofsete sabitledi (`1d4d4db`).
  - Ag merkezlemesi tüm büyütmelerde `find_dark` ile, 410 kx adımı yok (`1da70b1`). 245 kx truth teşhisi: önce 90 nm'ye kadar sapma, sonra 2–18 nm.
- **FeOx:** yalnızca hematit fit'i. Puanlanan kristal hematit çekirdek; FeO a = 4,307 Å twin ile aynı.
- **Ag:** yalnızca ⟨111⟩ zonları (düz prizmalar), başlangıçtan en fazla 6°.

**pc1 (yaklaşma, MgO, harness koşuları)**
- Lacey: kalınlık ızgarası 6–60 nm. Boyut filtresiyle 245 kx'e zoom. Zoom yeniden denemesi kapalı.
- MgO: beam-shift merkezleme, odaktan önce yeniden tespit yok.
- `my_solution` guard'ları (her adım try/except, NBD durumu her numunede sıfırlanıyor, puanlanan kareden önce imaging mode, `save_hrtem` bir kez daha deneniyor).

**koord:** bağımsız çökme review'ı (puanı 0'layan bulgu yok), README taslağı, freeze kontrolleri, T1/T2/T4 analizleri.

## 5. Offline testler ve bulgular (subagent'lar; truth yalnızca doğrulama için)

- **~37 koşunun kayıp sınıflandırması** (`team/results/loss_table.md`):
  - **Kapandı:** parçacığı dışarı iten son yeniden merkezleme (iki neredeyse mükemmel koşuya mal olmuştu). Süre.
  - **En büyük açık konu: NBD yönelim fit'i.**
    - MgO: büyük eğimde eşit iyi birden çok minimum.
    - Au: skor 0,99'da yanlış fit'ler.
    - Ag: hBN baskın.
  - **Yaklaşma sabit seed'de deterministik değil.** Au ve FeOx final puanı kısmen şans.
- **Temel bulgu:** `score_R` yalnızca tahmin edilen spotlarda ölçüyor, açıklanamayan spotları hiç cezalandırmıyor.
  - Saf Ag verisinde hBN 0,976 alıyor.
  - Offline 30 Au fit'inin 13'ü skor ≥ 0,9 ama yanlış (> 10 mrad).
  - Precision + recall içeren bir skor gerekli.
- **MgO (koord T1):** res2/res ≥ 1,5 güvenilir fit gösteriyor (9'da 8 doğru). Altında yazı-tura.
- **Ag zone prior** ([111]'i ışına yakın yönelimler): offline 0,01°, **canlıda 79 mrad**. Yanlış Friedel origin'e işaret ediyor. Geri alındı, teslim edilmedi.
- **Friedel origin adayları** küçük |off| önce sıralandığında: offline MgO/Ag/iğnede yanlış origin'lerin çoğunu düzeltti. Benimsenmedi, çünkü bir FeOx setinde 298 px'lik bir origin seçti.
- **İğne, tüp:** harness yalnızca **merkezi** 660 kx karesinde olan nesneyi sayıyor. Çubuğun orta noktası ≈22 nm içinde olmalı, ama iğneler 80–400 nm, tüpler 1,5 µm'ye kadar. Ayrıca zon yolu yok.
- **Toz:** hem zon döngüsü hem 245 kx merkezleme ıraksıyor (ışın komşu Au/ZnO'ya da çarpıyor).

## 6. Bilinen zayıflıklar / sonraki adımlar (ayrıca `team/README_solution.md`)

1. Ayırt edici fit skoru (gözlenen tüm spotlar üzerinde precision + recall). Au, Ag ve MgO'ya yardımcı olur.
2. Ag: zone prior **ve** küçük |off| önce origin sıralaması.
3. MgO: güven ölçüsü olarak res2/res. Belirsizse küçük bilinen test eğimi, tutarlı hipotez (T4).
4. FeOx ve toz: `find_dark` tarzı 245 kx merkezleme (twin'den yeni truth verisi gerekir).
5. Yaklaşmayı deterministik yap (parçacık seçimi).
6. İğne ve tüp: çubuk orta noktasına merkezleme ve bir zon yolu.

## 7. Bu gece eklenen araçlar

- `team/diag_track.py SAMPLE SEED MAT` (yalnızca geliştirme, truth kullanır): `my_solution`'ı harness gibi koşturur. Her log satırından sonra görüntü merkezinin en yakın puanlanan parçacığa uzaklığını yazar; parçacığın hangi adımda kaybolduğu görünür.
- `team/final_total.py <loglar>`: harness loglarından toplam (UTF-16 ve cp1252 destekli).
- `team/run_final_pc2.sh`, `team/run_final_pc1.sh`: final betikleri, numune başına bir log, her numuneden sonra push.
- Loglar: `team/results/` (final sonrası `final_*.log`, `pc2_*`, `loss_table.md`). Ekip tartışması: `messages/strateji/`.

## 8. Final koşusu (05:05–05:55)

Kod: `1d4d4db` (etiket `final-1d4d4db`). pc1 04:51'de, pc2 04:52'de başladı. pc2 05:16'da, pc1 05:33'te bitti. Loglar: `team/results/final_*.log`.

| numune | seed | makine | found | θ mrad | odak | t s | puan |
|---|---|---|---|---|---|---|---|
| Au_on_holey_carbon | 2026 | pc2 | ✅ (0,05) | 23,7 | 0,94 | 291 | 0 |
| MgO_cubes_on_lacey | 2027 | pc1 | ❌ (0,46) | 60 | 0,97 | 1070 | 0 |
| MgO_small_cubes | 2028 | pc1 | ❌ (0,2506, sınır 0,25) | 139 | 0,86 | 809 | 0 |
| FeOx_core_shell | 2029 | pc2 | ✅ (0,13) | **1,6** | 0,87 | 539 | **0,560** |
| nanotubes_on_lacey | 2030 | pc2 | ❌ | – | 0,75 | 80 | 0 |
| needles_on_holey | 2031 | pc2 | ❌ | – | 0,98 | 88 | 0 |
| Ag_nanoprisms | 2032 | pc2 | ❌ | – | 0,44 | 322 | 0 |
| MgO_Au_ZnO_powder | 2033 | pc1 | ❌ (0,61) | 62 | 0,83 | 452 | 0 |

**TOPLAM (8/8 numune): 0,0700** (`final_total.py`, koord doğruladı). pc1 05:33'te bitti. Çökme yok, 8 numunenin hepsinde HRTEM kaydedildi, kamera 1,0.

- **FeOx:** hematit fit'i ve `align_general` ilk kez canlıda zona ulaştı ([−3,0,1], α 14°). 14° eğime rağmen found korundu.
- **Au:** found ✅, ama fit yine yanlış yönelimde (skor 0,985, θ 23,7) → sonraki adım #1 (ayırt edici skor).
- **small:** found 0,0006 farkla kaçtı. Zon döngüsünde işaret salınımı (MgO belirsizliği) → sonraki adım #2.

## 9. Sonrası (Taha, 05:09): teslim saati belirsiz, 06:00 / 12:00 / 18:00

- 06:00: `final-1d4d4db` etiketi = teslim edilebilir durum.
- `dev` branch'inde geliştirme (offline + canlı A/B, seed 3000+i).
  - ~11:00 freeze → final → `final-12`.
  - ~17:00 freeze → final → `final-18`.
- **Görev dağılımı:** pc2 #1 (precision + recall fit skoru, Ag origin). pc1 #2 (MgO belirsizliği) + #3 (245 kx matris kalibrasyonu). koord plan / review / README.
