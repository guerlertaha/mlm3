import sys, json, math, time
sys.path.insert(0, "."); sys.path.insert(0, "..")
from mlm3 import edmore; edmore.setup()
from autoscript_tem_microscope_client import TemMicroscopeClient
from autoscript_tem_microscope_client.structures import StagePosition
from mlm3 import zone_axis as za
import lib_tem as L
m = TemMicroscopeClient(); m.connect("127.0.0.1", 7524); cfg = m.service.autoscript.server.configuration
met = lambda: json.loads(cfg.get_value("twin.metrics"))
for seed in map(int, sys.argv[1:]):
    m.specimen.stage.absolute_move(StagePosition(z=0.0))
    t = za.prepare(m, "MgO_small_cubes", seed); cfg.get_value("twin.lod=meso"); t0 = time.time()
    L.eucentric_height(m)
    print("seed %d: start %.2f um -> end %.2f um (%.0f s)" % (seed, t["eucentricZ_um"], met()["eucentricZ_um"], time.time() - t0))
