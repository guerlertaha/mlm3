import sys, json, math, time
sys.path.insert(0, "."); sys.path.insert(0, "..")
from mlm3 import edmore; edmore.setup()
from autoscript_tem_microscope_client import TemMicroscopeClient
from autoscript_tem_microscope_client.structures import StagePosition
from mlm3 import zone_axis as za
from tem_twin3.autoalign import AutoAligner
import lib_tem as L
m = TemMicroscopeClient(); m.connect("127.0.0.1", 7524); cfg = m.service.autoscript.server.configuration
met = lambda: json.loads(cfg.get_value("twin.metrics"))
mode = sys.argv[1]
for seed in map(int, sys.argv[2:]):
    m.specimen.stage.absolute_move(StagePosition(z=0.0))
    t = za.prepare(m, "MgO_small_cubes", seed); cfg.get_value("twin.lod=meso"); t0 = time.time()
    if mode == "coarse+aa":
        L.eucentric_height(m, log=lambda *a: None, ladder=((20000, 0.3, 10e-6),))
    e1 = met()["eucentricZ_um"]; t1 = time.time() - t0
    res = AutoAligner(m, log=lambda *a: None).run(fix=True, steps=["z"])
    e2 = met()["eucentricZ_um"]
    print("%s seed %d: start %.2f | after coarse %.2f (%.0f s) | after AA z %.2f um (%.0f s total) | %s" %
          (mode, seed, t["eucentricZ_um"], e1, t1, e2, time.time() - t0, str(res)[:120]))
cfg.get_value("twin.lod=auto")
