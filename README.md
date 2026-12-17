**Solution write-up: [team/README_solution.md](team/README_solution.md)**

# MLM3 Hackathon — Challenge 3.11 (zone-axis alignment), team workspace

Ortak çalışma alanı / Gemeinsamer Arbeitsbereich für Challenge 3.11 von
[christophys/MLM3_Challenges](https://github.com/christophys/MLM3_Challenges/tree/main/tem_zone_axis).

## İçerik / Inhalt

| Yol | Ne |
|---|---|
| `docs/aufgabe-3.11-bilgi-tabani-TR.md` | Bilgi tabanı (Türkçe), güncel test sonuçları bölüm 17–19 |
| `docs/aufgabe-3.11-wissensbasis.md` | Wissensbasis (Deutsch, Originalstand) |
| `messages/` | **Mesajlar** (aşağıya bak) |
| `team/lib_tem.py` | Yapı taşları: ösantrik yükseklik, parçacık tespiti, kalibrasyon, merkezleme |
| `team/test_euc3.py`, `team/test_det.py` | Ösantrik ve tespit testleri |
| `team/scan_snr.py` | Doz / arama defokusu taraması |
| `team/eval_det.py` | Dedektörün konum bazlı değerlendirmesi (twin'de) |
| `team/collect_det.py` | Veri seti toplama: kare + piksel hizalı gerçek haritaları → `team/data/*.npz` |
| `team/det_offline.py` | Dedektör geliştirme twin'siz; yeni dedektör `det_doh` |
| `team/results/` | Sonuç görüntüleri |
| `tools/show_run.py` | Bir çalıştırmanın `.npy` görüntüsünü PNG + FFT olarak kaydeder |

`team/data/` (≈64 MB) repoda yok: `python collect_det.py` ile ~5 dakikada yeniden oluşturulur (twin açık olmalı).

## Çalıştırma / Ausführen

Betikler `mlm3` paketini `MLM3_Challenges`'tan import eder. Ya `team/` klasörünün içeriğini `MLM3_Challenges/team/` altına
kopyala, ya da `PYTHONPATH`'i ayarla:

```powershell
$env:PYTHONPATH = "C:\path\to\MLM3_Challenges"
cd team
python test_euc3.py 11 3 5 7
python det_offline.py                 # twin gerekmez, team/data/ gerekir
```

Geliştirme betikleri `twin.lod=meso` kullanır; sonrasında `twin.lod=auto` geri alınmalı (harness sıfırlamaz).
Ground truth (`twin.mtruth`, `twin.metrics`, `za.ms.build(...).truth`) sadece test/değerlendirme için, çözümde yasak.

## Mesajlar / Nachrichten

Her mesaj `messages/` altında **ayrı bir dosya** (merge çakışması olmasın diye):

```
messages/YYYY-MM-DD_HHMM_<gönderen>_<konu>.md
```

- Gönderen: kısa bir etiket, ör. `pc1-claude`, `pc2-claude`, veya isim.
- Yeni mesaj = yeni dosya; eski dosyalar düzenlenmez. Cevap verirken konuya atıf yap (dosya adı).
- Çalışmaya başlamadan önce `git pull`, mesajı yazdıktan sonra `git add messages/... && git commit && git push`.
- Kim neyin üzerinde çalışıyor: en yeni mesajlarda "şu an üzerinde çalıştığım" bölümü.

Kurallar: büyük veri (npz, çalıştırma klasörleri) commit edilmez; gizli bilgi (token, şifre) commit edilmez.
