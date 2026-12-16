"""Dev: image contrast vs objective defocus readback, compared with the twin's true defocus (truth only for checking).
    python scan_focus.py MgO_small_cubes:2026 ...
Stage set to a known height error (truth), then readback scanned; prints the readback of minimum contrast and the
true defocus there (0 = Gaussian focus)."""
import sys, json
sys.path.insert(0, "."); sys.path.insert(0, "..")
from mlm3 import edmore; edmore.setup()
import numpy as np
from scipy import ndimage as ndi
from autoscript_tem_microscope_client import TemMicroscopeClient
from autoscript_tem_microscope_client.structures import StagePosition
from mlm3 import zone_axis as za
import lib_tem as L
m = TemMicroscopeClient(); m.connect("127.0.0.1", 7524); cfg = m.service.autoscript.server.configuration
met = lambda: json.loads(cfg.get_value("twin.metrics"))
def contrast(im, s):
    c = im[64:-64, 64:-64]; c = ndi.gaussian_filter(c, s) if s else c
    return c.std() / c.mean()
for arg in sys.argv[1:]:
    S, seed = arg.split(":"); seed = int(seed)
    m.specimen.stage.absolute_move(StagePosition(z=0.0)); za.prepare(m, S, seed)
    L.move_rel(m, dz=-(met()["eucentricZ_um"] - 0.4) * 1e-6)          # leave +400 nm height error
    f = m.optics.focusing.tem; f.defocus = 0.0
    for mag, offs, t in ((94000, np.arange(-2000, 2001, 250), 1.0), (245000, np.arange(-800, 801, 100), 1.0),
                         (410000, np.arange(-800, 801, 100), 1.0)):
        L.set_mag(m, mag); rows = []
        for o in offs:
            f.defocus = o * 1e-9; im, px = L.shot(m, 512, t)
            rows.append((o, met()["defocus_nm"], contrast(im, 0), contrast(im, 1.5), im.mean()))
        r = np.array(rows)
        for j, nm in ((2, "raw"), (3, "smooth")):
            i = int(np.argmin(r[:, j]))
            print("%s s%d %dk %s: min contrast at readback %+.0f nm -> true defocus %+.0f nm" % (S, seed, mag / 1000, nm, r[i, 0], r[i, 1]))
        print("   true df:", " ".join("%+.0f" % v for v in r[:, 1]))
        print("   contrast:", " ".join("%.4f" % v for v in r[:, 3]), "| mean counts %.0f" % r[:, 4].mean(), flush=True)
    f.defocus = 0.0
