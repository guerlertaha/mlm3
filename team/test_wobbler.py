"""Dev: set_scherzer accuracy. Steers onto the nearest truth particle, leaves a height error, runs the wobbler,
prints the final true defocus error vs Scherzer (truth only for checking).
    python test_wobbler.py MgO_small_cubes:2026:0.7 Au_on_holey_carbon:11:-1.2 ...   (sample:seed:height error um)"""
import sys, json, math, time
sys.path.insert(0, "."); sys.path.insert(0, "..")
from mlm3 import edmore; edmore.setup()
import numpy as np
from autoscript_tem_microscope_client import TemMicroscopeClient
from autoscript_tem_microscope_client.structures import StagePosition
from mlm3 import zone_axis as za
import lib_tem as L
m = TemMicroscopeClient(); m.connect("127.0.0.1", 7524); cfg = m.service.autoscript.server.configuration
met = lambda: json.loads(cfg.get_value("twin.metrics"))
def centre():
    L.shot(m, 128, 0.02); return np.array(json.loads(cfg.get_value("twin.mtruth"))["last"]["centre_nm"], float)
for arg in sys.argv[1:]:
    S, seed, dz = arg.split(":"); seed = int(seed); dz = float(dz)
    m.specimen.stage.absolute_move(StagePosition(z=0.0)); za.prepare(m, S, seed)
    L.move_rel(m, dz=-(met()["eucentricZ_um"] - dz) * 1e-6)
    L.set_mag(m, 46000); c0 = centre()
    ps = sorted(za.ms.build(S).truth(c0[0]-2000, c0[1]-2000, c0[0]+2000, c0[1]+2000)["particles"], key=lambda p: math.hypot(p["x_nm"]-c0[0], p["y_nm"]-c0[1]))
    tg = np.array([ps[0]["x_nm"], ps[0]["y_nm"]])
    for _ in range(6):
        d = tg - centre()
        if np.hypot(*d) < 10: break
        L.move_rel(m, dx=d[0] * 1e-9 / 0.88, dy=d[1] * 1e-9 / 0.88)
    for mag, tm in ((245000, 5.0),):
        m.optics.focusing.tem.defocus = 0.0; t0 = time.time()
        L.set_scherzer(m, mag=mag, tilt_mrad=tm)
        t = met(); print("%s s%d dz %+.1f um | %dk tilt %g mrad: defocus error vs Scherzer %+.0f nm | %.0f s" % (
            S, seed, dz, mag / 1000, tm, t["defocus_nm"] - t["scherzer_nm"], time.time() - t0), flush=True)
