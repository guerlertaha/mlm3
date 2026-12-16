import sys, json, math, time, numpy as np
sys.path.insert(0, "."); sys.path.insert(0, "..")
from mlm3 import edmore; edmore.setup()
from autoscript_tem_microscope_client import TemMicroscopeClient
from autoscript_tem_microscope_client.structures import StagePosition
from mlm3 import zone_axis as za
import lib_tem as L
m = TemMicroscopeClient(); m.connect("127.0.0.1", 7524); cfg = m.service.autoscript.server.configuration
met = lambda: json.loads(cfg.get_value("twin.metrics"))
q = lambda *a: None
for seed in map(int, sys.argv[1:]):
    L._CAL.clear()
    m.specimen.stage.absolute_move(StagePosition(z=0.0))
    za.prepare(m, "MgO_small_cubes", seed); cfg.get_value("twin.lod=meso"); t0 = time.time()
    L.eucentric_height(m, log=q, ladder=((20000, 0.3, 10e-6),)); e0 = met()["eucentricZ_um"]
    im, px = L.search_shot(m, 46000, t=2.0); p = L.pick_particle(L.find_particles(im, px))
    if p is None: print("seed", seed, "no particle"); continue
    L.centre_on(m, 46000, p, t=2.0, log=q)
    t1 = time.time()
    L.z_focus(m, mag=94000, log=q)
    print("seed %d: coarse %.2f um -> z_focus on particle %.2f um (%.0f s) | total %.0f s" % (seed, e0, met()["eucentricZ_um"], time.time() - t1, time.time() - t0))
cfg.get_value("twin.lod=auto")
