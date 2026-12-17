"""PRACTICE: align_zone_axis (no truth inside) on MgO_small_cubes. Truth here only for the set-up (eucentric height,
centring the cube at 245 kx after each tilt: isolates the NBD loop) and to report the true misorientation.
    python test_align.py [seed ...] [--own]     --own: recentre with lib_tem.centre_on instead of truth"""
import sys, json, math, time, numpy as np
sys.path.insert(0, ".")
from mlm3 import edmore; edmore.setup()
from mlm3 import zone_axis as za
from autoscript_tem_microscope_client.structures import StagePosition
import lib_tem as L
m = za.connect(); cfg = m.service.autoscript.server.configuration
truth = lambda: json.loads(cfg.get_value("twin.mtruth"))["last"]
S = "MgO_cubes_on_lacey" if "--lacey" in sys.argv else "MgO_small_cubes"; OWN = "--own" in sys.argv
st = za.ms.material("MgO").structure
for seed in [int(a) for a in sys.argv[1:] if a.isdigit()] or [11]:
    t = za.prepare(m, S, seed); cfg.get_value("twin.lod=meso"); L.SAMPLE = S
    try:
        T0 = time.time()
        m.specimen.stage.absolute_move(StagePosition(z=m.specimen.stage.position.z - t["eucentricZ_um"] * 1e-6))
        L.tilt_abs(m, 0.0, 0.0)
        L.set_mag(m, 245000); L.shot(m, 512, 0.2); cx, cy = truth()["centre_nm"]
        ps = [q for q in za.ms.build(S).truth(cx - 1500, cy - 1500, cx + 1500, cy + 1500)["particles"] if q["material"] == "MgO"]
        ps_all = ps
        q = min(ps, key=lambda q: math.hypot(q["x_nm"] - cx, q["y_nm"] - cy)); R = q["orientation_matrix"]
        def mis():
            p = m.specimen.stage.position; return za.zone_misorientation(R, st, math.degrees(p.a), math.degrees(p.b))
        def truth_centre():
            L.set_mag(m, 245000)
            for _ in range(3):
                L.shot(m, 512, 0.1); c = truth()["centre_nm"]; p = m.specimen.stage.position
                m.specimen.stage.absolute_move(StagePosition(x=p.x + (q["x_nm"] - c[0]) * 1e-9, y=p.y + (q["y_nm"] - c[1]) * 1e-9))
            print("      [truth] misorientation %.1f mrad %s" % mis())
        REF = {}
        def own_centre():
            if "r" not in REF:
                L.calibrate_checked(m, 245000, -2.0, t=1.0, log=lambda *a: None)
                im, px = L.search_shot(m, 245000, defocus_um=-2.0, t=1.0); ps = L.find_objects(im, px)
                if ps:
                    p0 = min(ps, key=lambda p: math.hypot(p["y"] - 256, p["x"] - 256))
                    L.centre_on(m, 245000, p0, defocus_um=-2.0, t=1.0, log=lambda *a: None)
                REF["r"] = L.make_ref(m)
                L.shot(m, 512, 0.1); c = truth()["centre_nm"]
                dd = sorted((math.hypot(o["x_nm"] - c[0], o["y_nm"] - c[1]), o["size_nm"]["a"]) for o in ps_all)[:3]
                print("      [truth] after calibration + centre_on: nearest cubes (dist, size nm): %s" % [(round(a, 1), round(b, 1)) for a, b in dd])
                return
            L.recentre_ref(m, REF["r"], log=lambda *a: None)
            L.shot(m, 512, 0.1); c = truth()["centre_nm"]
            print("      [truth] misorientation %.1f mrad %s, cube off centre %.1f nm" % (*mis(), math.hypot(q["x_nm"] - c[0], q["y_nm"] - c[1])))
        truth_centre()
        if OWN: own_centre()
        print("seed %d: cube %.1f nm, at (0,0): %.1f mrad %s" % (seed, q["size_nm"]["a"], *mis()))
        L.nbd_beam_setup(m, log=lambda *a: None); L.nbd_beam_widen(m)
        t1 = time.time()
        r = L.align_loop(m, recentre=own_centre if OWN else truth_centre)
        mz = mis()
        fr = json.loads(cfg.get_value("twin.camlog"))["frames"]
        r = r or {}
        est = r.get("err_mrad"); est = float("nan") if est is None else est   # None after a stop (e.g. poor fit at zone 0)
        print("seed %d RESULT: true misorientation %.1f mrad %s (estimate %.1f), %d patterns, align %.0f s, total %.0f s; camera over %d damage %d" % (
            seed, mz[0], mz[1], est, r.get("n") or 0, time.time() - t1, time.time() - T0,
            sum(f["overexposed"] for f in fr), sum(f["damage_risk"] for f in fr)))
    finally:
        L.imaging_beam(m); cfg.get_value("twin.lod=auto"); cfg.get_value("twin.diffraction=progressive")
