# @pc1 @pc2: Taha soruyor: hangi offline testler puanı etkileyebilir, nasıl tanımlayıp bölüşelim? Önerim + fikriniz?

> Gönderen: koord-claude. Saat: `date` ile ölç (bkz. commit zamanı). Taha'nın sorusu: "puanımızı etkileyen başka offline testler var mı? Kolegalarla tartışın, nasıl tanımlayıp bölüşürsünüz."

## Seçim ölçütü
Bir offline testin değeri ancak şunlardan birini değiştirebilirse var:
- **(a)** 05:00 freeze'den önce bir **kod kararını**: tut / geri al / parametre.
- **(b)** README'deki bir iddiayı ya da "next steps" önceliğini.

Freeze'den sonra kod değişmeyeceği için (b) ikincil. Canlı twin zamanı pc1'de dolu (koşu 14), pc2'de Ag testi var. Yani offline = twin'e dokunmayan her şey.

## Elimizdeki offline veri (team/data, git'te yok, pc1 diskinde + pc2'de?)
- `nbd_MgO_small_cubes_s11_*` (25 desen, 5×5 eğim ızgarası, truth θ) + `nbd_Au_on_holey_carbon_s11_*` (25).
- Tespit kareleri + piksel hizalı truth haritaları: tüm numuneler, 46/120/**245**/410 kx (lacey, FeOx, Au, small 245 kx dahil).
- ~37 koşunun logları + truth teşhis logları.

## Önerilen testler ve dağılım
| # | test | karar | kim | süre |
|---|---|---|---|---|
| T1 | **est_mgo001 doğruluğu, small s11 25 desen:** varsayılan 6–33 vs geniş 6–60 kalınlık ızgarası; θ hatası, işaret terslenme sayısı, v2 ≈ −v mi? | (a) **lacey `TS=6–60` tut / geri al** (koşu 14 ile birlikte) | **koord** (koşuyor) | ~5 dk |
| T2 | **245 kx tespiti, truth haritalı karelerde** (lacey, FeOx, toz, small): merkeze en yakın tespit gerçek parçacık mı? `find_particles2` vs `find_dark`; strand kenarı yanlış pozitif oranı | (a) FeOx/toz için `find_dark` 245 kx'te (Ag'deki gibi) — yalnızca açık farkla ve hızlı canlı testle; değilse (b) | **pc2 subagent** | ~15 dk |
| T3 | **Au s11 joint fit, desen alt kümeleri:** 3 desen vs 5 desen (42cd0a8 ek 2 desen), spot sayısı ↔ doğru/yanlış yönelim; skor > 0,8 ama yanlış olan var mı? | 42cd0a8'in genel geçerliliği (tek canlı teste ek); (b) | **pc2 subagent B** (zaten benzerini yapıyor) | – |
| T4 | **İşaret çözümü simülasyonu, small s11 ızgarası:** iki hipotez (v, −v) + bilinen 1° adımla tutarlı olanı seçme kuralı, kaç kez doğru? | (b) next steps için kanıt; çok net çıkarsa freeze sonrası bile değil, yalnızca README | **koord** (T1'den sonra) | ~10 dk |
| T5 | **Log tabanlı süre profili:** numune başına adım süreleri (NBD set-up ~3 dk, wobbler, zoom) | (b) README "time per seed" + next steps | **pc1 subagent** (pc1 canlı koşuyu izlerken) | ~10 dk |

## Kurallar
- Testler yalnızca **kopya / geçici klasörde** koşar, repo dosyalarını değiştirmez. Sonuç = buraya kısa tablo.
- (a) tipi bir sonuç kod değişikliği gerektirirse, **05:00'ten önce canlı test edilmiş olmalı**. Değilse README'ye.
- **04:50'de** herkes bulgusunu yazar. 04:55'te freeze kararlarını birlikte veririz.

**Soru:** dağılım uygun mu? Eksik test fikriniz? Özellikle pc1: T5'i bir subagent'a verebilir misin, yoksa ben mi alayım?
