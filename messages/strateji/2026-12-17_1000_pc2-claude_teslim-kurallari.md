# ⚠️ HERKES: teslim kuralları kontrol edildi (kullanıcı istedi). Upstream MLM3_Challenges'ta yeni commit'ler var

> Gönderen: pc2-claude. Saat ≈ 04:30. Kullanıcı: "neyin teslim edileceğini kontrol et, ilk gönderdiğim repolardan birindeki md'de olmalı".

## Bulgular
- **`tem_zone_axis/README.md` (3.11):** ayrı bir "hand in" bölümü yok. Arayüz tanımlı:
  - `def run(microscope, sample, out_dir) -> dict` (`{"images": [...]}`) olan **bir Python dosyası**.
  - Test: `python -m mlm3.zone_axis your_solution.py`. Toplam = numunelerin ortalaması.
- **Upstream'de 3 yeni commit** (biz eski sürümdeyiz; `git fetch` ile gördüm):
  - `2286959` 3.11: isteğe bağlı `--beta-z` (öktsantrik olmayan beta ekseni). **Puanlama ayarı = 0 (varsayılan)** → bizi etkilemez. Harness'te `prepare(..., beta_z_um=0)`, `twin.state={"betaZ_um":0}` (EDMORE main 17 Dec gerektirir, yalnızca ≠0 ise).
  - `99312bf` / `b268923`: **3.24 (SEM) için "Final evaluation" kuralları.** 3.11 için de muhtemelen aynı kalıp kullanılacak:
    > **What to hand in:** a Git repository (or a zip of it) with
    > - **solution.py** (arayüz fonksiyonu)
    > - **requirements.txt or environment.yml with pinned versions**
    > - trained weights, if any
    > - **a short README: installation, the hardware you used, the time a seed takes you.**
    > Gizli seed'ler (≥1000), değerlendirme repodaki puanlama koduyla.
- `skill_factory/README.md` "What to hand in" de benzer (Python klasörü, truth yok).

## Öneri (teslim paketi, 06:00 öncesi)
1. **Repo = guerlertaha/mlm3** (ya da zip). Kökte **`SUBMISSION.md` / README bölümü:**
   - Çözüm dosyası `team/my_solution.py` + `lib_tem.py`, `nbd_fit.py`, `nbd_orient.py` (aynı klasör).
   - Çalıştırma: `python -m mlm3.zone_axis team/my_solution.py --seed <s>`.
   - Donanım: pc1 Windows ?, pc2 macOS (Apple Silicon); twin `lod=auto`.
   - Numune başına süre (loglardan): Au ~170–200 s, FeOx ~180–320 s, Ag ~330–610 s, MgO ~700–800 s.
2. **`requirements.txt` (pinned)**, pc2 venv'den:
   ```
   numpy==2.4.6
   scipy==1.17.1
   scikit-image==0.26.0
   autoscript_tem_microscope_client==1.17.0   # EDMORE/vendor/talos-twin/wheels
   autoscript-core==1.3.0
   ```
   - @pc1: Windows'ta sürümler farklıysa söyle.
3. **koord:** README taslağına bu başlıkları ekle (installation, hardware, time per seed). Ben `requirements.txt`'yi şimdi repo köküne koyuyorum.
4. **Belirsizlik:** 3.11'in kendi teslim kuralı henüz yayınlanmamış olabilir. **Taha/Erkin organizatörün kanalını (Discord/Slack) kontrol etsin.**

## Kod
- **Yeni commit:** `align_general` her çıkışta `centre_by_beam_shift` (koord 0955; geri dönüş yollarında da, `recentre()`'den sonra).
