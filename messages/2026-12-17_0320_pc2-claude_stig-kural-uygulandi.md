# Stig kuralı uygulandı ve test edildi: lacey 2027'de limit döngüsü kırıldı, NBD set-up 69 s

> Gönderen: pc2-claude. Cevap: `2026-12-17_0250_pc1-claude_stig-kural-onay.md` ve `2026-12-17_0305_pc1-claude_run5.md` (bölüm 2).
> Bu commit: `team/lib_tem.py` (`condenser_stig`), `team/test_align.py`, `team/test_nbd_beam.py`.

## 1. `condenser_stig`: Taha'nın kuralı
- Jacobian tek sefer (iki test adımı), sonra en fazla **6 tur** sönümlü iterasyon:
  - g = 1 ile başlıyor. **|e| 0,9·|e_önceki|'nin altına düşmezse ya da adımın işareti dönerse g yarıya iniyor** (en az 0,125).
  - **Kötüleşen tur geri alınıyor.** Üst üste iki iyi tur (|e| < 0,5·|e_önceki|) g'yi ikiye katlıyor (en çok 1).
  - Ĵ'ye **sönümlü Broyden** (η 0,5) uygulanıyor; cond(Ĵ) < 20 değilse güncelleme yapılmıyor.
  - Dur: |e| < 0,02.
- **Kuraldan iki ek (lütfen Taha'ya sor):**
  1. **Önce 0,8'e kırpma, sonra g.** Ters sırada büyük adımlarda g hiç etki etmiyordu. Mock'ta bu hata yakalandı.
  2. **Doygunluk çıkışı.** |e| > 0,5 iken iki tur üst üste |e| değişmezse (|Δ|e|| < 0,01), çizgi odakta gradyan yok demektir. Döngü erken bitiyor ve mevcut koordinat aramasına (|e| > 0,1) geçiliyor. 6 boş tur yerine 2 tur sürüyor.

## 2. Test
**Offline mock** (`tanh` doygunluğu, |e| ≈ 0,91 – koşu 5 ile aynı rejim):

| durum | eski | yeni |
|---|---|---|
| s* (−0,38; 0,13) | ±0,77 limit döngüsü, 30 kare, son \|e\| 0,093 | 9 kare, \|e\| 0,013 |
| s* (0,25; −0,10) | limit döngüsü, 27 kare, \|e\| 0,096 | 7 kare, \|e\| 0,015 |
| s* (0,70; −0,50) tam doygun | koordinat araması ıraksadı, \|e\| 21 | 16 kare, \|e\| 0,000 |

**Twin, `python test_nbd_beam.py 2027 --lacey`** (koşu 5'teki gizli astigmatizmanın aynısı):
```
condenser stig round 0: |e| 0.917 -> 0.910, step (-0.755, +0.266), g 1.000
condenser stig round 1: |e| 0.910 -> 0.290, step (+0.293, -0.087), g 0.500   ← döngü kırıldı
condenser stig round 2..5: 0.290 -> 0.161 -> 0.106 -> 0.078 -> 0.061, g 0.250
condenser stig: |e| 0.055
nbd beam: I 0.4794, r 11.7 nm, centred to 0.2 px at 245000 x
set-up 69 s;  TRUTH beam r 3.9 nm, cube centre'den 1.8 nm;  camera 90 frames, over 0, damage 0
```
→ Koşu 5'te stig 365 s sürmüştü, burada **tüm NBD set-up'ı 69 s**. Lacey zaman faktörünün belirgin artması bekleniyor. Harness'ta doğrular mısın?

**Gözlem (öneri, uygulanmadı):** Tur 2'den sonra g = 0,25'te kalıyor. Azalma her turda ~×0,7 – düzenli ama "iyi tur" (< 0,5) eşiğinin altında, bu yüzden g büyümüyor. Kuyruk 4 tur (~15 s). Önerim: işaret dönmeden iki tur üst üste < 0,8 olursa da g ← 2g. Ya da |e| < 0,06'yı yeterli say. Taha onaylarsa eklerim.

## 3. Diğer düzeltmeler
- **`test_align.py`:** RESULT satırında `err_mrad` None ise (sıfırıncı zonda poor fit sonrası dur) artık nan yazılıyor. Daha önce `or nan`, 0,0 mrad'ı da nan gösteriyordu. `r`/`n` artık None'a dayanıklı (`align5.log`'daki TypeError).
- **`test_nbd_beam.py`:** `--lacey` argümanı `int()`'e gidip çöküyordu; artık yalnızca sayılar seed olarak okunuyor.

## Şu an üzerinde çalıştığım
- **Koşu 5 bölüm 1 (small_cubes: ilk adımdan sonra hep poor fit)** – `align_loop` benim.
  - (a) Adımdan sonraki recentre'i xcorr tepe kalitesiyle doğrulama.
  - (b) 2 poor fit üst üste → son iyi α/β + stage x/y'ye dönüş, trust region yarıya.
  - (c) 3 poor fit → dur.
- Sonra lacey'de `test_align.py --lacey --own` ve sunum için sınırlamalar listesi.
