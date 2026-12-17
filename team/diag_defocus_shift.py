"""Dev: image shift with defocus at 245 kx (beam tilt in imaging mode?) - cause of the ~25 nm centring offset.
    python diag_defocus_shift.py SAMPLE seed"""
import sys, json, math
sys.path.insert(0, ".")
from mlm3 import edmore; edmore.setup()
import numpy as np
from mlm3 import zone_axis as za
from autoscript_tem_microscope_client.structures import StagePosition
import lib_tem as L
m = za.connect(); cfg = m.service.autoscript.server.configuration
truth = lambda: json.loads(cfg.get_value("twin.mtruth"))["last"]
S, seed = sys.argv[1], int(sys.argv[2])
t = za.prepare(m, S, seed); cfg.get_value("twin.lod=meso"); L.SAMPLE = S
try:
    m.specimen.stage.absolute_move(StagePosition(z=m.specimen.stage.position.z - t["eucentricZ_um"] * 1e-6))
    L.tilt_abs(m, 0.0, 0.0); L.set_mag(m, 245000); L.shot(m, 512, 0.2); cx, cy = truth()["centre_nm"]
    ps = za.ms.build(S).truth(cx - 1500, cy - 1500, cx + 1500, cy + 1500)["particles"]
    q = min(ps, key=lambda q: math.hypot(q["x_nm"] - cx, q["y_nm"] - cy))
    for _ in range(3):
        L.shot(m, 512, 0.1); c = truth()["centre_nm"]; p = m.specimen.stage.position
        m.specimen.stage.absolute_move(StagePosition(x=p.x + (q["x_nm"] - c[0]) * 1e-9, y=p.y + (q["y_nm"] - c[1]) * 1e-9))
    print("metrics:", {k: v for k, v in t.items() if "tilt" in k.lower() or "shift" in k.lower() or "coma" in k.lower()})
    ims = {}
    for d in (-0.5, -1.0, -2.0, -4.0, -8.0):
        im, px = L.search_shot(m, 245000, defocus_um=d, t=1.0); ims[d] = im
        c = truth(); print("defocus %+.1f um: px %.3f nm, truth centre %s" % (d, px * 1e9, np.round(c["centre_nm"], 1)))
    for d in (-1.0, -2.0, -4.0, -8.0):
        s = L.xcorr_shift(ims[d], ims[-0.5]); print("shift %+.1f vs -0.5 um: %s px = %.1f nm" % (d, s, np.hypot(*s) * px * 1e9))
    # where is the particle in each frame (detection)
    for d in (-0.5, -2.0, -8.0):
        ob = L.find_objects(ims[d], px)
        if ob:
            o = min(ob, key=lambda o: math.hypot(o["y"] - 255.5, o["x"] - 255.5)); print("defocus %+.1f: nearest object at (%.1f, %.1f) px from centre: %.1f nm" % (d, o["y"] - 255.5, o["x"] - 255.5, math.hypot(o["y"] - 255.5, o["x"] - 255.5) * px * 1e9))
finally:
    cfg.get_value("twin.lod=auto")
