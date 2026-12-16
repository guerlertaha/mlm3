"""Dev: focus wobbler. Image shift between beam tilt +t and -t vs the twin's true defocus (truth only to steer/check).
    python scan_wobbler.py MgO_small_cubes:2026 [mag] [tilt_mrad]"""
import sys, json, math
sys.path.insert(0, "."); sys.path.insert(0, "..")
from mlm3 import edmore; edmore.setup()
import numpy as np
from autoscript_tem_microscope_client import TemMicroscopeClient
from autoscript_tem_microscope_client.structures import StagePosition, Point
from mlm3 import zone_axis as za
import lib_tem as L
m = TemMicroscopeClient(); m.connect("127.0.0.1", 7524); cfg = m.service.autoscript.server.configuration
met = lambda: json.loads(cfg.get_value("twin.metrics"))
S, seed = sys.argv[1].split(":"); seed = int(seed)
mag = float(sys.argv[2]) if len(sys.argv) > 2 else 245000; tm = float(sys.argv[3]) if len(sys.argv) > 3 else 5.0
def centre():
    L.shot(m, 128, 0.02); return np.array(json.loads(cfg.get_value("twin.mtruth"))["last"]["centre_nm"], float)
m.specimen.stage.absolute_move(StagePosition(z=0.0)); za.prepare(m, S, seed)
L.move_rel(m, dz=-met()["eucentricZ_um"] * 1e-6)
L.set_mag(m, 46000); c0 = centre()
ps = sorted(za.ms.build(S).truth(c0[0]-1500, c0[1]-1500, c0[0]+1500, c0[1]+1500)["particles"], key=lambda p: math.hypot(p["x_nm"]-c0[0], p["y_nm"]-c0[1]))
tg = np.array([ps[0]["x_nm"], ps[0]["y_nm"]])
for _ in range(6):
    d = tg - centre()
    if np.hypot(*d) < 10: break
    L.move_rel(m, dx=d[0] * 1e-9 / 0.88, dy=d[1] * 1e-9 / 0.88)
print("on particle", ps[0].get("shape"), ps[0].get("size_nm"), "offset nm", np.round(tg - centre(), 1))
L.set_mag(m, mag); f = m.optics.focusing.tem; bt = m.optics.deflectors
for o in (-600, -300, -150, 0, 150, 300, 600):
    f.defocus = o * 1e-9; tdf = met()["defocus_nm"]
    res = []
    for ax in ((1, 0), (0, 1)):
        bt.beam_tilt = Point(x=ax[0] * tm * 1e-3, y=ax[1] * tm * 1e-3); a, px = L.shot(m, 512, 1.0)
        bt.beam_tilt = Point(x=-ax[0] * tm * 1e-3, y=-ax[1] * tm * 1e-3); b, _ = L.shot(m, 512, 1.0)
        res.append(L.xcorr_shift(a, b) * px * 1e9)
    bt.beam_tilt = Point(x=0, y=0)
    print("true df %+6.0f nm | shift tilt-x (r,c) %s nm | tilt-y %s nm | px %.3f nm" % (tdf, np.round(res[0], 2), np.round(res[1], 2), px * 1e9), flush=True)
f.defocus = 0.0
