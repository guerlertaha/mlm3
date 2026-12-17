"""Dev: NBD patterns of single particles at known tilts, for the Laue-circle estimator (truth only for set-up and as
reference). pc2's nbd_beam_setup / nbd_beam_widen / nbd_pattern are used unchanged.
    python collect_nbd.py Au_on_holey_carbon:11 MgO_small_cubes:11 ...
Per sample: eucentric height and centring from truth, alpha = beta = 0, NBD beam set-up, then a tilt grid
(alpha, beta in -2..2 deg, 1 deg steps); at each tilt the particle is recentred from truth and a pattern recorded.
Writes data/nbd_<sample>_s<seed>_a<a>_b<b>.npz: pat, px (1/nm), mrad_per_px, meta (true misorientation, zone axis,
orientation matrix R, tilts, beam tilt truth if available)."""
import sys, json, math, time
from pathlib import Path
sys.path.insert(0, "."); sys.path.insert(0, "..")
from mlm3 import edmore; edmore.setup()
import numpy as np
from mlm3 import zone_axis as za
from autoscript_tem_microscope_client.structures import StagePosition
from autoscript_tem_microscope_client.enumerations import ProjectorMode
import lib_tem as L
m = za.connect(); cfg = m.service.autoscript.server.configuration
truth = lambda: json.loads(cfg.get_value("twin.mtruth"))["last"]
OUT = Path("data"); OUT.mkdir(exist_ok=True)
GRID = [(a, b) for a in (-2.0, -1.0, 0.0, 1.0, 2.0) for b in (-2.0, -1.0, 0.0, 1.0, 2.0)]
MAT = {"Au_on_holey_carbon": "Au", "MgO_small_cubes": "MgO", "MgO_cubes_on_lacey": "MgO", "Ag_nanoprisms": "Ag",
       "FeOx_core_shell": "Fe2O3_hematite", "MgO_Au_ZnO_powder": None, "needles_on_holey": "ZnO", "nanotubes_on_lacey": "graphite"}
for arg in sys.argv[1:]:
    S, seed = arg.split(":"); seed = int(seed)
    t = za.prepare(m, S, seed); cfg.get_value("twin.lod=meso"); L.SAMPLE = S
    try:
        m.specimen.stage.absolute_move(StagePosition(z=m.specimen.stage.position.z - t["eucentricZ_um"] * 1e-6))
        L.tilt_abs(m, 0.0, 0.0)
        L.set_mag(m, 245000); L.shot(m, 512, 0.2); cx, cy = truth()["centre_nm"]
        ps = za.ms.build(S).truth(cx - 1500, cy - 1500, cx + 1500, cy + 1500)["particles"]
        if MAT.get(S):
            ps = [q for q in ps if q.get("material") == MAT[S]] or ps
        q = min(ps, key=lambda q: math.hypot(q["x_nm"] - cx, q["y_nm"] - cy)); R = q["orientation_matrix"]
        st = za.ms.material(q["material"]).structure
        def mis():
            p = m.specimen.stage.position; return za.zone_misorientation(R, st, math.degrees(p.a), math.degrees(p.b))
        def truth_centre():
            m.optics.projector_mode = ProjectorMode.IMAGING; L.imaging_beam(m); L.set_mag(m, 245000)
            for _ in range(3):
                L.shot(m, 512, 0.1); c = truth()["centre_nm"]; p = m.specimen.stage.position
                m.specimen.stage.absolute_move(StagePosition(x=p.x + (q["x_nm"] - c[0]) * 1e-9, y=p.y + (q["y_nm"] - c[1]) * 1e-9))
        truth_centre()
        print("%s s%d: particle %s %s %s, at 0/0: %.1f mrad %s" % (S, seed, q["material"], q.get("shape"), q.get("size_nm"), *mis()), flush=True)
        L.nbd_beam_setup(m, log=lambda *a: None); L.nbd_beam_widen(m, log=lambda *a: None)
        for a, b in GRID:
            L.tilt_abs(m, a, b); truth_centre()
            pat, pxi = L.nbd_pattern(m, log=lambda *a: None)
            mz = mis(); met = json.loads(cfg.get_value("twin.metrics"))
            meta = dict(sample=S, seed=seed, alpha=a, beta=b, mis_mrad=mz[0], uvw=list(mz[1]) if mz[1] is not None else None,
                        R=R, material=q["material"], size_nm=q.get("size_nm"), shape=q.get("shape"),
                        beam_tilt_truth=met.get("beamTilt_mrad") or met.get("beam_tilt_mrad"))
            np.savez_compressed(OUT / ("nbd_%s_s%d_a%+.0f_b%+.0f.npz" % (S, seed, a, b)), pat=pat.astype(np.float32), px=pxi,
                                mrad_per_px=pxi * L.LAM_NM * 1e3, meta=json.dumps(meta, default=float))
            print("  a %+.0f b %+.0f: %.1f mrad %s" % (a, b, mz[0], mz[1]), flush=True)
    finally:
        m.optics.projector_mode = ProjectorMode.IMAGING
        try: L.imaging_beam(m)
        except Exception: pass
        print("lod:", cfg.get_value("twin.lod=auto"))
