# overview_search live: per sample/seed, the truth offset of the object at the centre at 46 kx (score uses <= 0.25)
#   python test_search.py needles_on_holey:2026 Ag_nanoprisms:11 ...
import sys, json, time
sys.path.insert(0, "."); sys.path.insert(0, "..")
from mlm3 import edmore; edmore.setup()
from autoscript_tem_microscope_client import TemMicroscopeClient
from autoscript_tem_microscope_client.structures import StagePosition
from mlm3 import zone_axis as za
import lib_tem as L
m = TemMicroscopeClient(); m.connect("127.0.0.1", 7524); cfg = m.service.autoscript.server.configuration
for arg in sys.argv[1:]:
    sample, seed = arg.split(":"); seed = int(seed)
    L.SAMPLE = sample; L._CAL.clear(); L._last_px.clear()
    m.specimen.stage.absolute_move(StagePosition(z=0.0))
    za.prepare(m, sample, seed); cfg.get_value("twin.lod=meso"); t0 = time.time()
    L.eucentric_height(m, log=lambda *a: None, ladder=((20000, 0.3, 10e-6),))       # coarse only
    t1 = time.time() - t0
    pick = L.overview_search(m, log=print)
    L.set_mag(m, 46000); o, d = za.object_at_centre(m, sample)
    print("%s seed %d: found %s | TRUTH object at centre 46 kx: %s, offset %s | z err %.1f um | %.0f s (coarse z %.0f s)" % (
        sample, seed, pick is not None, (o or {}).get("info", {}).get("population") if o else None,
        None if d is None else round(d, 3), json.loads(cfg.get_value("twin.metrics"))["eucentricZ_um"], time.time() - t0, t1),
        flush=True)
print("lod:", cfg.get_value("twin.lod=auto"))
