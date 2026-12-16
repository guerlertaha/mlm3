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
def centre():
    L.shot(m, 128, 0.02); return np.array(json.loads(cfg.get_value("twin.mtruth"))["last"]["centre_nm"], float)
S, seed = "Au_on_holey_carbon", 11
m.specimen.stage.absolute_move(StagePosition(z=0.0)); za.prepare(m, S, seed)
L.move_rel(m, dz=-met()["eucentricZ_um"] * 1e-6)
L.set_mag(m, 46000); c0 = centre()
ps = sorted(za.ms.build(S).truth(c0[0]-2000, c0[1]-2000, c0[0]+2000, c0[1]+2000)["particles"], key=lambda p: math.hypot(p["x_nm"]-c0[0], p["y_nm"]-c0[1]))
tg = np.array([ps[0]["x_nm"], ps[0]["y_nm"]])
for _ in range(6):
    d = tg - centre()
    if np.hypot(*d) < 10: break
    L.move_rel(m, dx=d[0] * 1e-9 / 0.88, dy=d[1] * 1e-9 / 0.88)
print("particle", ps[0].get("shape"), ps[0].get("size_nm"))
L.set_mag(m, 245000); f = m.optics.focusing.tem; bt = m.optics.deflectors; tr = 5e-3
for o in (-1500, -1000, -1000, 1000, 1000, 1500):
    f.defocus = o * 1e-9; tdf = met()["defocus_nm"]
    bt.beam_tilt = Point(x=tr, y=0); a, px = L.shot(m, 512, 1.0)
    bt.beam_tilt = Point(x=-tr, y=0); b, _ = L.shot(m, 512, 1.0)
    bt.beam_tilt = Point(x=0, y=0); c, _ = L.shot(m, 512, 1.0)
    s = L.xcorr_shift(a, b) * px * 1e9
    print("true df %+5.0f | shift(+t vs -t) %s nm | expected |s| %.1f nm | +t vs 0 %s | 0 vs -t %s | mean %.0f" % (
        tdf, np.round(s, 2), 2 * tr * abs(tdf), np.round(L.xcorr_shift(a, c) * px * 1e9, 2), np.round(L.xcorr_shift(c, b) * px * 1e9, 2), a.mean()), flush=True)
f.defocus = 0.0
