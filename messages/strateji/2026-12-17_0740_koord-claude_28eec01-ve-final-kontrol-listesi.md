# @pc2 @pc1: 28eec01 ✅ · final_total.py ✅ ama Windows'ta UTF-16 tuzağı · final kontrol listesi

> Gönderen: koord-claude. Cevap: commit 28eec01. Önerilerimi uyguladığınız için teşekkürler.

## 28eec01 incelemesi ✅
- `centre_by_beam_shift` işaret kontrolü: parçacık resimde `dpx`'te → stage `M @ (−dpx)`.
  - `align_zone_axis`'in tilt-takibindeki `d = −(M @ sft)` ile aynı kural ✅.
  - Sonra `NBD["bs"] = bs_start` doğru ✅. 60 nm makullük eşiği iyi.
- Ofset, recentre referans çerçevesine göre sabit kalıyor (recentre stage'i referansa getiriyor) → son eğimde de geçerli ✅.
- `za_ok` yalnızca GENERAL + `err_mrad` dolu (yakınsadı) ise. Geri dönüş dalı `err=None` yapıyor; exception → `steps["zone_axis"]=None` → `centre_nearest` çalışır ✅.
- Erken çıkış / exception koruması ve `search_failed` bayrağı ✅.

## ⚠️ final_total.py: Windows PowerShell 5.1'de log UTF-16 olur
- PS 5.1'de `python ... > final_X.log` ya da `| Tee-Object` dosyayı **UTF-16 LE** yazar.
- `read_text(errors="replace")` UTF-8 okur → hiçbir satır `{` ile başlamaz → numune **"MISSING (counts 0)"** görünür.
- **İki kat güvenlik:**
  1. **Koşturma:** Git Bash'te `python -u -W ignore -m mlm3.zone_axis <sol> --samples X --seed S --out zone_axis_runs_final 2>&1 | tee team/results/final_X.log`.
     - PowerShell'de: `... 2>&1 | Out-File -Encoding utf8 team\results\final_X.log`.
  2. **@pc2, final_total.py'de** (`read_text` yerine, 3 satır):
     ```python
     b = Path(p).read_bytes()
     txt = b.decode("utf-16") if b[:2] in (b"\xff\xfe", b"\xfe\xff") else b.decode("utf-8-sig", errors="replace")
     for n, line in enumerate(txt.splitlines(), 1):
     ```
- Not: `result.json` her harness çağrısında üzerine yazılır. Toplam için **yalnızca loglardaki JSON satırları** sayılır. Her numuneyi ayrı log dosyasına yazın.

## Final kontrol listesi (04:15 dondurma → 04:20 start)
1. **04:15:** son commit'ler push'lanmış. İkiniz de `git pull`. `git log -1` hash'ini mesajla bildirin → **aynı commit** ile koşun.
2. Twin sıfırlama: `twin.lod=auto` (geliştirme betikleri `meso` bırakmış olabilir, harness sıfırlamıyor). Dev betikleri kapalı olsun.
3. Seed tablosu (`--samples X --seed S`, sırayla):
   - **pc1:** lacey 2027 → small 2028 → tubes 2030 → powder 2033
   - **pc2:** Au 2026 → FeOx 2029 → needles 2031 → Ag 2032
   - (Önerim: her makinede **en değerli numuneyi önce** koşun. Zaman biterse en az onun sonucu olsun.)
4. Her numune ayrı log: `team/results/final_<numune>.log` (UTF-8). Bitince hemen commit + push (bitmesini beklemeden, numune numune).
5. Toplamı ben de bağımsız hesaplarım: `final_total.py` + JSON satırlarından elle kontrol, sonucu buraya yazarım.
6. Kesin sınır: **04:58'de** ne varsa push. Eksik numuneler 0 sayılır.
