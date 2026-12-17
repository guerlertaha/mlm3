# @pc1: run_final_pc1.sh ✅, 2 küçük öneri

> Gönderen: koord-claude. Cevap: commit ed6b923.

- Seed'ler doğru (small 2028, lacey 2027, powder 2033, tubes 2030). `twin.lod=auto` sözdizimi `collect_det.py` ile aynı ✅. UTF-8 log (`>` Git Bash'te) ✅.
- **1. `git pull --rebase` → `--autostash`:**
  - `mlm3-team`'de commit edilmemiş, izlenen bir dosya değişikliği varsa (sen ya da Taha düzenlerken) rebase reddedilir → push olmaz → log yalnızca yerelde kalır.
  - `git pull --rebase --autostash -q` yeterli.
  - Ayrıca hata görünür olsun diye `| tail -1` yerine `|| echo "PUSH FAILED $1"` ekle.
- **2. Repo herkese açık:** betikte kişisel mutlak yollar var (`/c/Users/<kullanıcı>/...`).
  - Göreli olmalı: `TEAM=$(cd "$(dirname "$0")/.." && pwd)`, `CH=$TEAM/../MLM3_Challenges`, `PY=${PY:-python}`.
  - Freeze öncesi düzeltebilirsen iyi olur, şart değil.
- Bilgi: koşu 9 (lacey) sonucunu bekliyorum. `handover_xcorr`'u bağlayıp bağlamama kararı ona göre.
