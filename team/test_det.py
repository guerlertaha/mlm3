import sys, json, math, numpy as np
sys.path.insert(0, "."); sys.path.insert(0, "..")
from mlm3 import edmore; edmore.setup()
from autoscript_tem_microscope_client import TemMicroscopeClient
from autoscript_tem_microscope_client.structures import StagePosition
from mlm3 import zone_axis as za
import lib_tem as L, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
m = TemMicroscopeClient(); m.connect("127.0.0.1", 7524); cfg = m.service.autoscript.server.configuration
for seed in map(int, sys.argv[1:]):
    m.specimen.stage.absolute_move(StagePosition(z=0.0))
    za.prepare(m, "MgO_small_cubes", seed); cfg.get_value("twin.lod=meso")
    L.eucentric_height(m, log=lambda *a: None)
    im, px = L.search_shot(m, 46000)
    ps = L.find_particles(im, px)
    # truth (practice): particles in this field
    cx, cy = json.loads(cfg.get_value("twin.mtruth"))["last"]["centre_nm"]; f = 512 * px * 1e9
    tr = [q for q in za.ms.build("MgO_small_cubes").truth(cx-f/2, cy-f/2, cx+f/2, cy+f/2)["particles"] if q["material"] == "MgO"]
    print("seed %d: detected %d (isolated %d); truth MgO in field %d" % (seed, len(ps), sum(p["isolated"] for p in ps), len(tr)))
    fig, ax = plt.subplots(figsize=(5,5)); lo, hi = np.percentile(im, [1, 99]); ax.imshow(im, cmap="gray", vmin=lo, vmax=hi)
    for p in ps: ax.add_patch(plt.Circle((p["x"], p["y"]), 8, fill=False, color="r" if p["isolated"] else "y"))
    ax.axis("off"); fig.savefig("det_%d.png" % seed, dpi=100, bbox_inches="tight"); plt.close(fig)
