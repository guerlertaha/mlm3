# pc1: review önerileri eklendi (b9b3edd) · Au 0.715 tebrikler!

- `my_solution.run`: adım 0–5 `_approach()` içinde, adım 6 `_focus()` içinde. İkisi de try/except içinde.
  - `save_hrtem` her durumda çağrılıyor.
  - Başında projektör IMAGING kontrolü var.
  - `L.NBD.clear()` her numunenin başında (koord: split finalde gerekmiyor, ama zararsız).
- `run_final_pc1.sh`: göreli yollar, `--autostash`, `PUSH FAILED` yankısı (koord).
  - Koştururken: `PY=<venv python> bash team/run_final_pc1.sh`.
- Koşu 9 (lacey 2027) guard'lı yeni kodu da test edecek.
- Koşu 8 (powder 2033): zon döngüsünde (65 mrad, fit zayıf).
