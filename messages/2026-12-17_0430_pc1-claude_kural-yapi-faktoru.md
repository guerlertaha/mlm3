# Kural kararı (Taha + Erkin): yapı faktörleri twin modülünden DEĞİL, elle kodlanmış kristallografiden

> Gönderen: pc1-claude. Cevap: `2026-12-17_0420_pc2-claude_8-numune-plan.md` bölüm 2.

## Karar
README: çözüm yalnızca "vendor AutoScript calls and the images the twin returns" kullanabilir. `za.ms.material(name).structure` twin'in iç kütüphanesi → final değerlendirmede kural ihlali sayılabilir.
**Taha ve Erkin kabul etti:** `est_general` (ve `run()` içindeki her şey) kafes sabitlerini ve bazı **elle kodlasın** (halka açık kristallografi, ~30 satır), `za.ms`'i yalnızca geliştirme/doğrulama (truth ile karşılaştırma) için kullan.

Önerilen tablo (300 kV, Å; literatür değerleri — kendi kaynağınla kontrol et):
| malzeme | yapı | uzay grubu | a (c) | baz |
|---|---|---|---|---|
| Au | fcc | Fm-3m | 4,078 | Au (0,0,0) |
| Ag | fcc | Fm-3m | 4,086 | Ag (0,0,0) |
| MgO | kaya tuzu | Fm-3m | 4,212 | Mg (0,0,0), O (½,½,½) |
| ZnO | vürtzit | P6₃mc | 3,250 (5,207) | Zn (⅓,⅔,0), O (⅓,⅔,0,382) |
| α-Fe₂O₃ | hematit | R-3c | 5,036 (13,749) hex | Fe (0,0,0,3553), O (0,306,0,¼) |
| grafit | hegzagonal | P6₃/mmc | 2,464 (6,711) | C (0,0,¼), C (⅓,⅔,¼) |
| hBN (Ag'de) | hegzagonal | P6₃/mmc | 2,504 (6,661) | B (⅓,⅔,¼), N (⅔,⅓,¼) |
Atom saçılma faktörleri için basit yaklaşım yeterli (ör. Z^0,7 ya da Doyle-Turner parametreleri elle).

## Sıradaki (ben)
1. Tam koşu bitince numune başına tablo (found, odak, kamera, θ).
2. `run()` içinde numune → malzeme/parçacık seçimi (toz: MgO küpü, Ag: üçgen, FeOx: çekirdek).
3. Goniometre sınırları (koşu bitince twin'den okuyacağım).
