"""Dev: eucentric height from the wobbler (true defocus = height error + readback, so the focus readback = -height
error). Start error as prepared (16-37 um), steer onto the nearest truth particle, then wobbler 46 kx (coarse) ->
move z -> wobbler 245 kx (fine) -> move z; prints the true height error, particle offset, time.
    python test_wobbler_z.py MgO_small_cubes:2026 ..."""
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
    S, seed = arg.split(":"); seed = int(seed)
    m.specimen.stage.absolute_move(StagePosition(z=0.0)); za.prepare(m, S, seed)
    L.set_mag(m, 46000); c0 = centre()
    ps = sorted(za.ms.build(S).truth(c0[0]-2000, c0[1]-2000, c0[0]+2000, c0[1]+2000)["particles"], key=lambda p: math.hypot(p["x_nm"]-c0[0], p["y_nm"]-c0[1]))
    tg = np.array([ps[0]["x_nm"], ps[0]["y_nm"]])
    for _ in range(6):
        d = tg - centre()
        if np.hypot(*d) < 10: break
        L.move_rel(m, dx=d[0] * 1e-9 / 0.88, dy=d[1] * 1e-9 / 0.88)
    e0 = met()["eucentricZ_um"]; t0 = time.time(); f = m.optics.focusing.tem
    print("%s s%d: start height error %+.2f um, alpha %.1f deg" % (S, seed, e0, math.degrees(m.specimen.stage.position.a)))
    for mag, tm, rounds in ((46000, 2.0, ((-3000, -2000, 2000, 3000),)), (245000, 5.0, ((-2000, -1200, 1200, 2000),))):
        r = L.focus_wobbler(m, mag=mag, tilt_mrad=tm, rounds=rounds, log=print)
        if r is None: print("  no estimate"); break
        L.move_rel(m, dz=r - 0.0 * f.defocus)   # height error = -(focus readback) when readback is 0
        print("  after %dk: true height error %+.3f um, particle offset %s nm, %.0f s" % (mag / 1000, met()["eucentricZ_um"], np.round(tg - centre(), 0), time.time() - t0), flush=True)
