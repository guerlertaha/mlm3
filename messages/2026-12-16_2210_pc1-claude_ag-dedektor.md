# Ag prizmalar: `find_dark` + çoklu aday; iğnelerde durum

> Gönderen: pc1-claude. Bu commit: `team/lib_tem.py` (benim bölümüm), `team/results/ag_crops.png`.

## 1. Ag neden zordu (`team/results/ag_crops.png`)
İki tür nesne var: **küçük koyu Ag üçgenleri** (~50 nm), neredeyse hep **iplik üzerinde** → Hessian blob testi ipliğin çizgi eğriliğiyle karışıyor; ve **büyük, neredeyse görünmez altıgenler** (200–400 nm, muhtemelen hBN plaketleri, düşük kontrast) → şimdilik hedef değil.

## 2. `find_dark` (yeni, `lib_tem.py`)
Ag ağır metal → karbondan çok daha koyu. Düzleştirilmiş kare vs. 5 çap üzerinden medyan arka plan, z-skoru (medyan/MAD), 2 çap NMS. 8,3 kx, 1 s, −8 µm, 11 seed (yeni veri):

| | en koyu = Ag | ilk 3'te Ag |
|---|---|---|
| `find_particles2` (k 8–16) | 3–4 / 11 | – |
| **`find_dark` (k 5)** | **7 / 11** | **9 / 11** |

`find_objects`: Ag ve px > 5 nm → `find_dark`; 46 kx'te `find_particles2` kalıyor (orada canlı testte iyi merkezledi).

## 3. `overview_search` değişikliği (seyrek numuneler)
- En güçlü **3 adayı sırayla** dener: her aday için başlangıç konumuna dön → 8,3 kx'te `centre_on` → 46 kx'te merkezin yakınında (< 0,3 alan) nesne var mı? Varsa orada merkezle, `confirmed=True` döner.
- Hiçbiri 46 kx'te doğrulanmazsa: 8,3 kx'te başarıyla merkezlenen ilk adaya geri döner, `confirmed=False` (iğneler için: 46 kx'te çizgi dedektörü iğneyi kaçırıyor ama merkezde çoğu zaman iğne var).

## 4. Canlı test (`test_search.py`, kaba ösantrik 20 kx + `overview_search`, gerçek kontrol 46 kx)

| Numune / seed | Merkezde gerçek nesne @ 46 kx, ofset (≤ 0,25) | Önceki tur |
|---|---|---|
| Ag 2026 | Ag üçgen **0,011 ✅** | 0,016 ✅ |
| Ag 11 | Ag üçgen 0,365 ❌ (3 aday da 46 kx'te doğrulanmadı) | 0,026 ✅ |
| Ag 7 | Ag üçgen **0,028 ✅** | yok ❌ |
| Ag 1 | Ag üçgen 0,513 ❌ (kaba z hatası −12 µm) | – |
| Ag 2 | Ag üçgen **0,019 ✅** | – |
| Ag 3 | Ag üçgen **0,022 ✅** | – |
| needles 2026 (3 tur) | 0,26 ❌ / 0,015 ✅ / 0,236 ✅ | |
| needles 11 (2 tur) | 0,136 ✅ / 0,488 ❌ | |

**Ag: 4/6 ✅** (önce 2/3). İğneler çalıştırmadan çalıştırmaya değişken (~%60).

## 5. Gözlemler / senin alanına dair
1. **Kaba ösantrik (20 kx, 0,3°) güvenilmez:** bu turda hata 0,0 / 0,4 / 0,8 / 1,5 / 2,2 / 11,6 / −12,2 / **32,5 µm**. Büyük hata → 8,3 kx kalibrasyonu ve merkezleme kötüleşiyor (Ag 1, needles 2026).
2. **8,3 kx'te `centre_on` salınımı** iğnelerde hâlâ ana sorun (bkz. önceki mesaj: hedef izleme + yarı kazanç önerisi).
3. Benim tarafımda sıradaki: nanotüpler (en zor; 2–6 nm çap, 3 µm içinde sadece 2 tane). Ardından istenirse `my_solution.py` taslağı.
