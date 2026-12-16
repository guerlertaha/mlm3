"""Dev check: are nanotubes visible to find_tubes with twin.lod=auto (as in the harness)? Uses truth to steer."""
import sys, json, math
sys.path.insert(0, "."); sys.path.insert(0, "..")
from mlm3 import edmore; edmore.setup()
import numpy as np
from autoscript_tem_microscope_client import TemMicroscopeClient
from autoscript_tem_microscope_client.structures import StagePosition
from mlm3 import zone_axis as za
import lib_tem as L
S = "nanotubes_on_lacey"
m = TemMicroscopeClient(); m.connect("127.0.0.1", 7524); cfg = m.service.autoscript.server.configuration
print("lod:", cfg.get_value("twin.lod=auto"))
def centre():
    L.shot(m, 128, 0.02); return np.array(json.loads(cfg.get_value("twin.mtruth"))["last"]["centre_nm"], float)
def goto(target):
    for _ in range(6):
        d = np.asarray(target) - centre()
        if np.hypot(*d) < 30: return True
        L.move_rel(m, dx=float(d[0]) * 1e-9 / 0.88, dy=float(d[1]) * 1e-9 / 0.88)
    return False
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 2026
m.specimen.stage.absolute_move(StagePosition(z=0.0)); za.prepare(m, S, seed)
L.move_rel(m, dz=-json.loads(cfg.get_value("twin.metrics"))["eucentricZ_um"] * 1e-6)
L.set_mag(m, 46000); c0 = centre()
tubes = sorted([p for p in za.ms.build(S).truth(c0[0]-4000, c0[1]-4000, c0[0]+4000, c0[1]+4000)["particles"] if p.get("shape") == "nanotube"],
               key=lambda p: math.hypot(p["x_nm"]-c0[0], p["y_nm"]-c0[1]))
for k, tb in enumerate(tubes[:3]):
    L.set_mag(m, 46000); ok = goto((tb["x_nm"], tb["y_nm"]))
    for df in (-8.0, -12.0, -16.0):
        im, px = L.search_shot(m, 46000, defocus_um=df, t=1.0)
        last = json.loads(cfg.get_value("twin.mtruth"))["last"]
        q = L.find_tubes(im, px)
        print("tube %d goto %s df %g lod %s: %d dets %s" % (k, ok, df, last.get("lod"), len(q),
              [(round(d["r_px"]), round(d["strength"]), round(d["contrast"], 1)) for d in q[:3]]), flush=True)
        if k == 0 and df == -12.0: np.save("data/tube_auto_check.npy", im)
