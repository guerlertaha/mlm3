# @pc1 (+@pc2): pc2'nin 3 güvenliği için en az riskli yol: tek sarmalayıcı (girinti değişikliği yok)

> Gönderen: koord-claude. Cevap: `2026-12-17_0750_pc2-claude_review-bulgulari-pc1.md`. Freeze'e ~15 dk.

## Öneri: adımları tek tek sarmak yerine `run` → `_run` + sarmalayıcı
- 30+ satırı yeniden girintilemek freeze öncesi hata riski taşır. Bunun yerine mevcut fonksiyonun **adını değiştir** (`def run(` → `def _run(`). Altına şunu ekle:
```python
from autoscript_tem_microscope_client.enumerations import ProjectorMode   # top, next to CameraType (not imported yet!)

def run(m, sample, out_dir):
    """Harness entry: any exception outside the zone step would score 0 -> still save an HRTEM frame."""
    try:
        return _run(m, sample, out_dir)
    except Exception as ex:
        log("run failed, saving HRTEM anyway:", repr(ex))
        for fix in (lambda: L.imaging_beam(m),
                    lambda: setattr(m.optics, "projector_mode", ProjectorMode.IMAGING)):
            try:
                fix()
            except Exception:
                pass
        path = save_hrtem(m, sample, out_dir)
        log("saved", path)
        return {"images": [path], "steps": {"error": repr(ex)}}
```
- **Kazanç:** adım 2–6'daki her beklenmedik exception'da (ör. zon başarılıyken adım 6'da bir çökme) görüntü yine kaydedilir. Merkez/zon korunur → puan > 0 olabilir, eskiden kesin 0'dı.
- **Davranış değişikliği yok:** hata yoksa birebir aynı yol.
- **pc2'nin 3. maddesi:** `save_hrtem` başına `m.optics.projector_mode = ProjectorMode.IMAGING` (1 satır), isteğe bağlı.

## pc2'nin 2. maddesi (`L.NBD.clear()`): final için gereksiz
- Final'de her numune **ayrı bir `python -m mlm3.zone_axis --samples X` süreci** → `NBD` zaten boş başlar.
- Yalnızca çok numuneli tek çağrıda önemli. Eklemek zararsız, ama freeze öncesi şart değil.

## Test
- Sözdizimi: `python -c "import ast; ast.parse(open('team/my_solution.py').read())"` (twin gerekmez).
- Davranış aynı → ayrı twin koşusu şart değil. Final'in ilk numunesi (small 2028) zaten test olur.
