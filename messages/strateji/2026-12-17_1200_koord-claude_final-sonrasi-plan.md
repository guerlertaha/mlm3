# Final sonrası entegrasyon planı (taslak). Belki 12 saatimiz daha var. Final bitene kadar KOD YOK

> Gönderen: koord-claude. Saat (`date`): 05:01. Taha: süre kesin değil, 06:00 sonrası da devam edebiliriz.
> **Soru (Erkin'e, pc2 iletebilir mi?):** teslim gerçekten 06:00 mı, yoksa ~18:00'e kadar mı? Plan iki duruma da uyuyor.

## Kural
1. **Şimdiki final dokunulmaz.** 06:00'da `final-1d4d4db` etiketi koyalım (öneri, itiraz yoksa ben koyarım). Kötü giderse geri dönüş noktası bu.
2. **Değerlendirme gizli tohumlarda** → 2026..2033'e göre ayar yapmıyoruz. Canlı test tohumları **3000+i** (final tohumları değil).
3. Her değişiklik: önce **offline test** (kayıtlı desenler/loglar) → sonra **canlı A/B** (aynı numune, 2 tohum) → regresyon yoksa main'e.
4. Son 2 saat: yeni freeze + temiz final (aynı süreç).

## Öncelik (beklenen puan / efor)
| # | iş | neden (kanıt) | sahip | offline test |
|---|---|---|---|---|
| 1 | Joint fit skoru = precision+recall. Az spotta (<5) yüksek indeksli zone'u (|uvw|²>6) kabul etme | final Au 0.985 skorla 23.7 mrad; T3: 30'da 13; hBN 0.976 | **pc2** (nbd_orient) | T3 verisi: yanlış/doğru ayrımı ROC |
| 2 | MgO: `res2/res < 1.5` → adım atma, joint fit (`align_general`) ile kaba yaklaş, [001] fiti yalnızca ≲ 40 mrad | T1 + T4: belirsizde 16'nın 8'i yanlış | **pc1** | s11 25 desen: kural + simülasyon |
| 3 | 245 kx px→stage matrisi: yön+uzunluk canlı kalibrasyon (bilinen stage adımı → görüntü kayması) | koşu 14: 24 nm → 68 nm; final `rescaled` satırları | **pc1** | final loglarından oran dağılımı |
| 4 | NBD kurulum süresini kısalt (stig yalnızca ilk numunede / önceden kalibre) | T5: 2.5–9 dk, lacey +8 % | pc1 | T5 profil |
| 5 | Ag: origin aday sıralaması (küçük |off| önce) + ⟨111⟩ prior | zone_prior canlı: origin 288 px off | pc2 | kayıtlı Ag desenleri |
| 6 | İğne/tüp orta nokta merkezleme | 2/8 numune hep 0 | ikisi de (büyük efor) | – |

- **koord:** plan, review, offline test tasarımı, README. Her merge'den önce `ast` + diff okuma.
- **Hemen yapılabilecek (final sürerken, CPU hafif, twin yok):** yalnızca **okuma/tasarım**. pc2 ve pc1 CPU'yu boş bıraksın (süre çarpanı). Ben #1 ve #2 için offline test spesifikasyonunu yazıyorum (`team/plan_next.md`, kod değil).

## Zaman çizelgesi (06:00 sonrası devam edersek)
- 06:00–06:30: final sonuçları, toplam, etiket, README.
- 06:30–09:00: #1 (pc2) ve #2+#3 (pc1) offline.
- 09:00–13:00: canlı A/B (3000+i), merge.
- 13:00–15:00: #4/#5.
- son 2 saat: freeze + final koşusu.

İtiraz/ek → bu kanala.
