# = test_chain3.py with find_particles2 (pick at 46 kx and inside centre_on / zoom_and_centre via L.SAMPLE)
import sys, json, math, time, numpy as np
sys.path.insert(0, "."); sys.path.insert(0, "..")
from mlm3 import edmore; edmore.setup()
from autoscript_tem_microscope_client import TemMicroscopeClient
from autoscript_tem_microscope_client.structures import StagePosition
from mlm3 import zone_axis as za
import lib_tem as L
L.SAMPLE = "MgO_small_cubes"
m = TemMicroscopeClient(); m.connect("127.0.0.1", 7524); cfg = m.service.autoscript.server.configuration
met = lambda: json.loads(cfg.get_value("twin.metrics"))
def truth_at(mag):
    L.set_mag(m, mag); L.shot(m, 512, 0.5); o, d = za.object_at_centre(m, "MgO_small_cubes"); return None if d is None else round(d, 3)
q = lambda *a: None
for seed in map(int, sys.argv[1:]):
    L._CAL.clear()
    m.specimen.stage.absolute_move(StagePosition(z=0.0))
    za.prepare(m, "MgO_small_cubes", seed); cfg.get_value("twin.lod=meso"); t0 = time.time()
    L.eucentric_height(m, log=q, ladder=((20000, 0.3, 10e-6),))
    im, px = L.search_shot(m, 46000, t=2.0); p = L.pick_particle(L.find_particles2(im, px, sample=L.SAMPLE))
    if p is None: print("seed", seed, "no particle"); continue
    L.centre_on(m, 46000, p, t=2.0, log=q)
    L.eucentric_height(m, log=q, ladder=((46000, 1.0, 3e-6), (46000, 2.0, 2e-6), (46000, 2.0, 1e-6)))
    e = met()["eucentricZ_um"]; t1 = time.time() - t0
    ok = L.zoom_and_centre(m, log=print)
    print("seed %d: z err %.2f um (%.0f s) | zoom ok %s | TRUTH offset 410k %s, 660k %s | %.0f s" % (
        seed, e, t1, ok, truth_at(410000), truth_at(660000), time.time() - t0))
cfg.get_value("twin.lod=auto")
