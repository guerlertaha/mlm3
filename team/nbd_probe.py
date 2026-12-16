"""PRACTICE ONLY (uses twin truth for the setup): NBD patterns of one MgO cube on a grid of stage tilts around its
[001] zone axis, with the BM-Ceta's own angular scale from the image metadata. Saves data/nbd_probe_<seed>.npz with
everything an offline model fit needs (patterns, stage tilts, cube orientation R, beam tilt tau, scales).
    python nbd_probe.py [seed] [--rot]      --rot: AutoAligner 'rot' first (hidden beam tilt -> ~0)"""
import sys, json, math, time, numpy as np
sys.path.insert(0, "."); sys.path.insert(0, "..")
from mlm3 import edmore; edmore.setup()
from autoscript_tem_microscope_client.structures import StagePosition, Point, CameraAcquisitionSettings
from autoscript_tem_microscope_client.enumerations import CameraType, ProjectorMode
from mlm3 import zone_axis as za
from tem_twin3.multiscale import fields as fl
from scipy.optimize import minimize

SEED = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 11
S = "MgO_small_cubes"; FULL_WELL, DAMAGE = 2500.0, 1e5; LAM_NM = 1.9687e-3
m = za.connect(); cfg = m.service.autoscript.server.configuration
truth = lambda: json.loads(cfg.get_value("twin.mtruth"))["last"]
metrics = lambda: json.loads(cfg.get_value("twin.metrics"))
def set_mag(n):
    mags = list(m.optics.magnification.available_values); m.optics.magnification.value = min(mags, key=lambda v: abs(math.log(v.nominal / n)))
shot = lambda: m.acquisition.acquire_camera_image(CameraType.BM_CETA, 512, 0.2)
flu = lambda t=0.05, n=512: m.acquisition.acquire_camera_image(CameraType.FLUCAM, n, t)
def beam_truth():
    flu(0.01); l = truth(); return np.array(l["centre_nm"], float), float(l["radius_nm"])
T0 = time.time()
m.specimen.stage.absolute_move(StagePosition(z=0.0))
t = za.prepare(m, S, SEED); cfg.get_value("twin.lod=meso"); cfg.get_value("twin.diffraction=meso")
try:
    m.specimen.stage.absolute_move(StagePosition(z=m.specimen.stage.position.z - t["eucentricZ_um"] * 1e-6))   # truth
    if "--rot" in sys.argv:
        from tem_twin3.autoalign import AutoAligner
        AutoAligner(m).run(fix=True, steps=["rot"])
    tau = metrics()["fullsim"]["tilt_mrad"]; print("beam tilt (truth) %s mrad, |.| %.2f" % (np.round(tau, 2), math.hypot(*tau)))
    set_mag(94000); shot(); cx, cy = truth()["centre_nm"]
    sp = za.ms.build(S)
    ps = [q for q in sp.truth(cx - 1500, cy - 1500, cx + 1500, cy + 1500)["particles"] if q["material"] == "MgO"]
    q = min(ps, key=lambda q: math.hypot(q["x_nm"] - cx, q["y_nm"] - cy))
    R = za.nearest_rotation(q["orientation_matrix"]); st = za.ms.material("MgO").structure; A = np.asarray(st.A, float)
    def mis001(ab):
        beam = (fl.stage_rotation(ab[0], ab[1]) @ R).T @ np.array([0, 0, 1.0])
        d = A.T @ np.array([0, 0, 1.0]); return math.acos(min(1, abs(beam @ d) / np.linalg.norm(d)))
    best = min((minimize(mis001, x0, method="Nelder-Mead", options=dict(xatol=1e-4, fatol=1e-9))
                for x0 in ([0, 0], [3, 3], [-3, -3], [3, -3], [-3, 3])), key=lambda r: r.fun)
    a0, b0 = best.x
    print("cube %.1f nm; [001] at alpha %.3f beta %.3f deg; at (0,0): %.1f mrad" % (q["size_nm"]["a"], a0, b0, mis001([0, 0]) * 1e3))
    def centre_stage():
        set_mag(94000)
        for _ in range(3):
            shot(); c = truth()["centre_nm"]; p = m.specimen.stage.position
            m.specimen.stage.absolute_move(StagePosition(x=p.x + (q["x_nm"] - c[0]) * 1.1e-9, y=p.y + (q["y_nm"] - c[1]) * 1.1e-9))
    m.specimen.stage.absolute_move(StagePosition(a=math.radians(a0), b=math.radians(b0))); centre_stage()
    m.detectors.screen.insert(); m.optics.projector_mode = ProjectorMode.DIFFRACTION; m.optics.spot_size_index = 9
    size = lambda v: (setattr(m.optics, "intensity", float(v)), beam_truth()[1])[1]
    v0 = min(np.arange(0.40, 0.601, 0.01), key=size); v0 = min(np.arange(v0 - 0.01, v0 + 0.0101, 0.001), key=size)
    m.optics.intensity = float(v0); print("crossover I %.4f, r %.2f nm" % (v0, beam_truth()[1]))
    def beam_on_cube():
        tgt = np.array([q["x_nm"], q["y_nm"]])
        for _ in range(2):
            c0, _ = beam_truth(); b = m.optics.deflectors.beam_shift; st_ = 50e-9
            m.optics.deflectors.beam_shift = Point(b.x + st_, b.y); c1, _ = beam_truth()
            m.optics.deflectors.beam_shift = Point(b.x, b.y + st_); c2, _ = beam_truth()
            J = np.column_stack([c1 - c0, c2 - c0]) / st_; dx, dy = np.linalg.solve(J, tgt - c0)
            m.optics.deflectors.beam_shift = Point(b.x + dx, b.y + dy)
        c, r = beam_truth(); return float(np.hypot(*(c - tgt))), r
    # camera lengths: Flucam field and BM-Ceta field (from metadata) at each
    cls = sorted(m.optics.camera_length.available_values, key=lambda v: v.nominal)
    cur = m.detectors.screen.measure_current(); print("screen current %.3g nA" % (cur * 1e9))
    rows = []
    for v in cls:
        m.optics.camera_length.value = v
        f = flu(0.05); d = f.data.astype(float); pxm = f.metadata.binary_result.pixel_size.x * 1e-9 * LAM_NM * 1e3
        b_ = d - np.median(d); mk = b_ > 0.5 * b_.max(); r_flu = math.sqrt(mk.sum() / math.pi)
        rate = cur / 1.602e-19 / (math.pi * (r_flu * 4096 / d.shape[0]) ** 2)
        rows.append((v.nominal, pxm * d.shape[0], rate, r_flu * pxm))
        print("CL %5.0f mm: flucam field %.1f mrad, disc r %.2f mrad, rate %.3g e/px/s" % (v.nominal * 1e3, pxm * d.shape[0], r_flu * pxm, rate))
    # trust the dose estimate only where the Flucam disc is the central beam (half-angle ~ convergence, < 1.2 mrad);
    # at short CL (<= 145 mm here) the 'disc' is something else and the rate is underestimated (damage!)
    ok = [r for r in rows if r[3] < 1.2 and r[2] < 0.3 * DAMAGE]
    cl, field_flu, rate, _ = min(ok, key=lambda r: abs(r[1] - 34.0))
    m.optics.camera_length.value = next(v for v in cls if v.nominal == cl)
    exposure = float(np.clip(0.5 * FULL_WELL * 18 / rate, 0.01, 2.0))
    print("using CL %.0f mm, flucam field %.1f mrad, rate %.3g, exposure %.2f s" % (cl * 1e3, field_flu, rate, exposure))
    m.detectors.screen.retract()
    settings = CameraAcquisitionSettings(camera_detector=CameraType.BM_CETA, size=1024, exposure_time=exposure, frame_combining=18)
    offs = [(0.0, 0.0)] + [(da, db) for da in (-2, -1, 1, 2) for db in (-2, -1, 0, 1, 2)] + [(0, -2), (0, -1), (0, 1), (0, 2)] \
        + [(0.3, 0), (0, 0.3), (-0.3, 0), (0, -0.3), (0.6, 0.4), (-0.4, 0.6), (3.5, 0), (0, 3.5), (-3.5, -2)]
    out = dict(R=R, a0=a0, b0=b0, tau=np.array(tau), seed=SEED, cl=cl, field_flu=field_flu, exposure=exposure, rate=rate)
    for i, (da, db) in enumerate(offs):
        m.detectors.screen.insert(); m.optics.projector_mode = ProjectorMode.IMAGING
        m.specimen.stage.absolute_move(StagePosition(a=math.radians(a0 + da - 0.5), b=math.radians(b0 + db - 0.5)))   # approach from below
        m.specimen.stage.absolute_move(StagePosition(a=math.radians(a0 + da), b=math.radians(b0 + db)))
        m.detectors.screen.retract(); m.optics.intensity = 0.75; m.optics.spot_size_index = 3; centre_stage()
        m.optics.spot_size_index = 9; m.optics.intensity = float(v0); m.detectors.screen.insert()
        m.optics.projector_mode = ProjectorMode.DIFFRACTION; off, rad = beam_on_cube(); m.detectors.screen.retract()
        img = m.acquisition.acquire_camera_image_advanced(settings)
        pat = img.data.astype(np.float32); md = img.metadata.binary_result
        if i == 0:
            print("BM-Ceta diffraction metadata: pixel_size %s %s" % (md.pixel_size.x, getattr(md.pixel_size, "unit", "")))
            try: print("  ", {k: getattr(img.metadata.optics, k) for k in dir(img.metadata.optics) if not k.startswith("_")})
            except Exception as ex: print("  no optics metadata", ex)
        p = m.specimen.stage.position; mis = mis001([math.degrees(p.a), math.degrees(p.b)]) * 1e3
        mz, uvw = za.zone_misorientation(R, st, math.degrees(p.a), math.degrees(p.b))
        print("%2d da %+.1f db %+.1f: [001] mis %5.1f mrad (nearest %s %.1f), beam %.1f nm off r %.1f, max %.0f, %.0f s" % (
            i, da, db, mis, uvw, mz, off, rad, pat.max(), time.time() - T0))
        k = "%02d" % i
        out["pat_" + k] = pat; out["ab_" + k] = np.array([math.degrees(p.a), math.degrees(p.b)]); out["mis_" + k] = mis
        out["px_" + k] = md.pixel_size.x
    frames = json.loads(cfg.get_value("twin.camlog"))["frames"]
    print("camera: %d frames, overexposed %d, damage %d, max fill %.2f" % (len(frames), sum(f["overexposed"] for f in frames),
          sum(f["damage_risk"] for f in frames), max(f["full_well_fraction"] for f in frames)))
    np.savez_compressed("data/nbd_probe_%d.npz" % SEED, **out)
finally:
    m.optics.projector_mode = ProjectorMode.IMAGING; cfg.get_value("twin.lod=auto"); cfg.get_value("twin.diffraction=progressive")
