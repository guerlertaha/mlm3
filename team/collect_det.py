"""Collect a detection dataset from the twin (development only): search frames + per-pixel truth.

    python collect_det.py                      # default list below
Writes data/<sample>_s<seed>_t<exp>_df<um>.npz with im (float32), labels (uint8; 2 = particle), inst (int32),
px (m), and meta (json). Stage at the true eucentric height (twin.metrics, dev shortcut), lod=meso, 46 kx, 512 px.
"""
import sys, json, time, base64
from pathlib import Path
sys.path.insert(0, "."); sys.path.insert(0, "..")
from mlm3 import edmore; edmore.setup()
import numpy as np
from autoscript_tem_microscope_client import TemMicroscopeClient
from autoscript_tem_microscope_client.structures import StagePosition
from mlm3 import zone_axis as za
import lib_tem as L

MAG, N = 46000, 512
RUNS = [("MgO_small_cubes", s) for s in (11, 7, 3, 5, 2026, 1, 2, 4)] + \
       [("Au_on_holey_carbon", s) for s in (2026, 11)] + [("MgO_cubes_on_lacey", s) for s in (2026, 11)]
SETTINGS = [(MAG, t, df) for t in (1.0, 4.0) for df in (-4.0, -8.0, -12.0)]
args = sys.argv[1:]
if args and args[0].startswith("--mags="):          # e.g. --mags=120000:1:-3,245000:2:-2  (mag:exposure:defocus_um)
    SETTINGS = [(float(a), float(b), float(c)) for a, b, c in (x.split(":") for x in args[0][7:].split(","))]
    args = args[1:]
if args:                                              # e.g. FeOx_core_shell:2026 needles_on_holey:11
    RUNS = [(a.split(":")[0], int(a.split(":")[1])) for a in args]
OUT = Path("data"); OUT.mkdir(exist_ok=True)

m = TemMicroscopeClient(); m.connect("127.0.0.1", 7524); cfg = m.service.autoscript.server.configuration


def truth_maps():
    t = json.loads(cfg.get_value("twin.mtruth")); n = t["n"]
    lab = np.frombuffer(base64.b64decode(t["labels"]), np.uint8).reshape(n, n)
    raw = base64.b64decode(t["instance"])
    inst = np.frombuffer(raw, np.int32 if len(raw) == 4 * n * n else np.int16).reshape(n, n).astype(np.int32)
    return lab, inst, t["last"]


try:
    for sample, seed in RUNS:
        t0 = time.time()
        m.specimen.stage.absolute_move(StagePosition(z=0.0))
        za.prepare(m, sample, seed); cfg.get_value("twin.lod=meso")
        L.move_rel(m, dz=-json.loads(cfg.get_value("twin.metrics"))["eucentricZ_um"] * 1e-6)
        f = m.optics.focusing.tem; f0 = f.defocus
        for mag, t, df in SETTINGS:
            L.set_mag(m, mag)
            f.defocus = f0 + df * 1e-6
            im, px = L.shot(m, N, t)
            lab, inst, last = truth_maps()
            f.defocus = f0
            name = "%s_s%d_t%g_df%g.npz" % (sample, seed, t, df) if mag == MAG else \
                "%s_s%d_m%dk_t%g_df%g.npz" % (sample, seed, mag / 1000, t, df)
            meta = dict(sample=sample, seed=seed, exposure=t, defocus_um=df, mag=mag, lod=last.get("lod"),
                        centre_nm=last.get("centre_nm"), field_nm=last.get("field_nm"))
            np.savez_compressed(OUT / name, im=im.astype(np.float32), labels=lab, inst=inst, px=px, meta=json.dumps(meta))
        print("%s seed %d: %d frames in %.0f s" % (sample, seed, len(SETTINGS), time.time() - t0), flush=True)
finally:
    print("lod:", cfg.get_value("twin.lod=auto"))
