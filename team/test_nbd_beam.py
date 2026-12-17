"""PRACTICE: nbd_beam_setup (no truth inside) after a truth set-up (eucentric, cube centred at 245 kx); truth checks
where the beam lands relative to the cube.   python test_nbd_beam.py [seed ...]"""
import sys, json, math, time, numpy as np
sys.path.insert(0, ".")
from mlm3 import edmore; edmore.setup()
from mlm3 import zone_axis as za
from autoscript_tem_microscope_client.structures import StagePosition
from autoscript_tem_microscope_client.enumerations import CameraType, ProjectorMode
import lib_tem as L
m = za.connect(); cfg = m.service.autoscript.server.configuration
truth = lambda: json.loads(cfg.get_value("twin.mtruth"))["last"]
S = "MgO_cubes_on_lacey" if "--lacey" in sys.argv else "MgO_small_cubes"
for seed in [int(a) for a in sys.argv[1:] if a.isdigit()] or [11]:
    t = za.prepare(m, S, seed); cfg.get_value("twin.lod=meso"); L.SAMPLE = S
    try:
        m.specimen.stage.absolute_move(StagePosition(z=m.specimen.stage.position.z - t["eucentricZ_um"] * 1e-6))
        L.set_mag(m, 245000); L.shot(m, 512, 0.2); cx, cy = truth()["centre_nm"]
        ps = [q for q in za.ms.build(S).truth(cx - 1500, cy - 1500, cx + 1500, cy + 1500)["particles"] if q["material"] == "MgO"]
        q = min(ps, key=lambda q: math.hypot(q["x_nm"] - cx, q["y_nm"] - cy))
        for _ in range(4):
            L.shot(m, 512, 0.2); c = truth()["centre_nm"]; p = m.specimen.stage.position
            m.specimen.stage.absolute_move(StagePosition(x=p.x + (q["x_nm"] - c[0]) * 1e-9, y=p.y + (q["y_nm"] - c[1]) * 1e-9))
        L.shot(m, 512, 0.2); c = truth()["centre_nm"]
        print("seed %d: cube %.1f nm, view centre off the cube by %.1f nm" % (seed, q["size_nm"]["a"], math.hypot(q["x_nm"] - c[0], q["y_nm"] - c[1])))
        t0 = time.time()
        L.NBD["verbose"] = 0; L.nbd_beam_setup(m); L.nbd_beam_widen(m)
        print("  set-up %.0f s" % (time.time() - t0))
        m.detectors.screen.insert(); m.optics.projector_mode = ProjectorMode.DIFFRACTION
        m.acquisition.acquire_camera_image(CameraType.FLUCAM, 512, 0.01); tb = truth()
        m.optics.projector_mode = ProjectorMode.IMAGING; m.detectors.screen.retract()
        print("  TRUTH beam r %.1f nm, off the cube centre by %.1f nm" % (tb["radius_nm"], math.hypot(tb["centre_nm"][0] - q["x_nm"], tb["centre_nm"][1] - q["y_nm"])))
        fr = json.loads(cfg.get_value("twin.camlog"))["frames"]
        print("  camera: %d frames, overexposed %d, damage %d, max rate %.3g" % (len(fr), sum(f["overexposed"] for f in fr), sum(f["damage_risk"] for f in fr), max(f["peak_rate_e_per_native_px_s"] for f in fr)))
    finally:
        L.imaging_beam(m); cfg.get_value("twin.lod=auto")
