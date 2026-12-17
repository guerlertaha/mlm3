"""PRACTICE: align_general (no truth inside) on any particle specimen. Truth only for the set-up (eucentric height,
centring the nearest particle of the sample's material at 245 kx after each tilt, unless --own) and the report.
    python test_general.py SAMPLE [seed ...] [--own]"""
import sys, json, math, time
sys.path.insert(0, ".")
from mlm3 import edmore; edmore.setup()
from mlm3 import zone_axis as za
from autoscript_tem_microscope_client.structures import StagePosition
import lib_tem as L
m = za.connect(); cfg = m.service.autoscript.server.configuration
truth = lambda: json.loads(cfg.get_value("twin.mtruth"))["last"]
S = sys.argv[1]; OWN = "--own" in sys.argv
MATS = L.GENERAL_MATS.get(S) or [L.ZONE_CRYSTAL[S]]
for seed in [int(a) for a in sys.argv[2:] if a.isdigit()] or [11]:
    t = za.prepare(m, S, seed); cfg.get_value("twin.lod=meso"); L.SAMPLE = S
    try:
        T0 = time.time()
        m.specimen.stage.absolute_move(StagePosition(z=m.specimen.stage.position.z - t["eucentricZ_um"] * 1e-6))
        L.tilt_abs(m, 0.0, 0.0)
        L.set_mag(m, 245000); L.shot(m, 512, 0.2); cx, cy = truth()["centre_nm"]
        ps = [q for q in za.ms.build(S).truth(cx - 1500, cy - 1500, cx + 1500, cy + 1500)["particles"] if q.get("material") in MATS]
        q = min(ps, key=lambda q: math.hypot(q["x_nm"] - cx, q["y_nm"] - cy)); R = q["orientation_matrix"]
        st = za.ms.material(q["material"]).structure
        def mis():
            p = m.specimen.stage.position; return za.zone_misorientation(R, st, math.degrees(p.a), math.degrees(p.b))
        def truth_centre():
            L.set_mag(m, 245000)
            for _ in range(3):
                L.shot(m, 512, 0.1); c = truth()["centre_nm"]; p = m.specimen.stage.position
                m.specimen.stage.absolute_move(StagePosition(x=p.x + (q["x_nm"] - c[0]) * 1e-9, y=p.y + (q["y_nm"] - c[1]) * 1e-9))
            print("      [truth] misorientation %.1f mrad %s" % mis(), flush=True)
        REF = {}
        def own_centre():
            if "r" not in REF:
                REF["r"] = L.make_ref(m); return
            L.recentre_ref(m, REF["r"], log=lambda *a: None)
            L.shot(m, 512, 0.1); c = truth()["centre_nm"]
            print("      [truth] misorientation %.1f mrad %s, particle off centre %.1f nm" % (*mis(), math.hypot(q["x_nm"] - c[0], q["y_nm"] - c[1])), flush=True)
        truth_centre()
        if OWN: own_centre()
        print("seed %d: %s %s %s, at (0,0): %.1f mrad %s" % (seed, q["material"], q.get("shape"), q.get("size_nm"), *mis()), flush=True)
        L.nbd_beam_setup(m, log=lambda *a: None); L.nbd_beam_widen(m, log=lambda *a: None)
        t1 = time.time()
        r = L.align_general(m, MATS, recentre=own_centre if OWN else truth_centre)
        mz = mis(); fr = json.loads(cfg.get_value("twin.camlog"))["frames"]
        import numpy as np
        for k, (pat, a, b, pxi) in enumerate(L.GEN_LAST):
            np.savez_compressed("data/gen_%s_s%d_%d.npz" % (S, seed, k), pat=pat.astype(np.float32), px=pxi, mrad_per_px=pxi * L.LAM_NM * 1e3,
                                meta=json.dumps(dict(sample=S, seed=seed, alpha=a, beta=b, R=R, material=q["material"]), default=float))
        est = r.get("err_mrad"); est = float("nan") if est is None else est
        print("seed %d RESULT %s: true misorientation %.1f mrad %s (estimate %.1f, zone %s, %s), %d patterns, align %.0f s, total %.0f s; camera over %d damage %d" % (
            seed, S, mz[0], mz[1], est, r.get("uvw"), r.get("mat"), r.get("n") or 0, time.time() - t1, time.time() - T0,
            sum(f["overexposed"] for f in fr), sum(f["damage_risk"] for f in fr)), flush=True)
    finally:
        L.imaging_beam(m); cfg.get_value("twin.lod=auto"); cfg.get_value("twin.diffraction=progressive")
