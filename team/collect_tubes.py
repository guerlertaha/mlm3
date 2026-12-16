"""Collect frames that contain nanotubes (development only: steers the stage with twin truth).

    python collect_tubes.py 2026 11          # seeds
For each seed: prepare nanotubes_on_lacey, stage to the true eucentric height, then for the 5 truth nanotubes
nearest the start: drive the field centre onto the tube (closed loop on twin.mtruth centre_nm), plus a second
view offset by ~0.4 um, and record frames at several magnifications/defoci with the per-pixel truth.
Writes data/nanotubes_on_lacey_s<seed>_tube<k>_<view>_m<mag>k_t<t>_df<df>.npz.
"""
import sys, json, math, base64
from pathlib import Path
sys.path.insert(0, "."); sys.path.insert(0, "..")
from mlm3 import edmore; edmore.setup()
import numpy as np
from autoscript_tem_microscope_client import TemMicroscopeClient
from autoscript_tem_microscope_client.structures import StagePosition
from mlm3 import zone_axis as za
import lib_tem as L

S = "nanotubes_on_lacey"
SETTINGS = [(21500, 1.0, -8.0), (21500, 1.0, -20.0), (46000, 1.0, -4.0), (46000, 1.0, -8.0), (46000, 1.0, -12.0),
            (14000, 1.0, -8.0)]
OUT = Path("data"); OUT.mkdir(exist_ok=True)
m = TemMicroscopeClient(); m.connect("127.0.0.1", 7524); cfg = m.service.autoscript.server.configuration


def centre():
    L.shot(m, 128, 0.02)
    return np.array(json.loads(cfg.get_value("twin.mtruth"))["last"]["centre_nm"], float)


def goto(target, tol_nm=30.0):
    for _ in range(6):
        d = np.asarray(target) - centre()
        if np.hypot(*d) < tol_nm:
            return True
        L.move_rel(m, dx=float(d[0]) * 1e-9 / 0.88, dy=float(d[1]) * 1e-9 / 0.88)
    return False


def truth_maps():
    t = json.loads(cfg.get_value("twin.mtruth")); n = t["n"]
    lab = np.frombuffer(base64.b64decode(t["labels"]), np.uint8).reshape(n, n)
    raw = base64.b64decode(t["instance"])
    inst = np.frombuffer(raw, np.int32 if len(raw) == 4 * n * n else np.int16).reshape(n, n).astype(np.int32)
    return lab, inst, t["last"]


try:
    for seed in map(int, sys.argv[1:]):
        m.specimen.stage.absolute_move(StagePosition(z=0.0))
        za.prepare(m, S, seed); cfg.get_value("twin.lod=meso")
        L.move_rel(m, dz=-json.loads(cfg.get_value("twin.metrics"))["eucentricZ_um"] * 1e-6)
        L.set_mag(m, 46000); c0 = centre()
        tubes = [p for p in za.ms.build(S).truth(c0[0] - 4000, c0[1] - 4000, c0[0] + 4000, c0[1] + 4000)["particles"]
                 if p.get("shape") == "nanotube"]
        tubes.sort(key=lambda p: math.hypot(p["x_nm"] - c0[0], p["y_nm"] - c0[1]))
        for k, tb in enumerate(tubes[:5]):
            for view, off in (("on", (0.0, 0.0)), ("off", (300.0, 250.0))):
                L.set_mag(m, 46000)
                ok = goto((tb["x_nm"] + off[0], tb["y_nm"] + off[1]))
                f = m.optics.focusing.tem; f0 = f.defocus
                for mag, t, df in SETTINGS:
                    L.set_mag(m, mag); f.defocus = f0 + df * 1e-6
                    im, px = L.shot(m, 512, t); lab, inst, last = truth_maps(); f.defocus = f0
                    meta = dict(sample=S, seed=seed, exposure=t, defocus_um=df, mag=mag, lod=last.get("lod"),
                                tube=dict(x_nm=tb["x_nm"], y_nm=tb["y_nm"], d=tb["size_nm"]["d"], L=tb["size_nm"]["L"]),
                                view=view, goto_ok=ok, centre_nm=last.get("centre_nm"))
                    np.savez_compressed(OUT / ("%s_s%d_tube%d_%s_m%dk_t%g_df%g.npz" % (S, seed, k, view, mag / 1000, t, df)),
                                        im=im.astype(np.float32), labels=lab, inst=inst, px=px, meta=json.dumps(meta))
            print("seed %d tube %d (d %.1f nm, L %.0f nm, %.2f um from start): done, goto %s" % (
                seed, k, tb["size_nm"]["d"], tb["size_nm"]["L"],
                math.hypot(tb["x_nm"] - c0[0], tb["y_nm"] - c0[1]) / 1000, ok), flush=True)
finally:
    print("lod:", cfg.get_value("twin.lod=auto"))
