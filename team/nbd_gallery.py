"""PRACTICE ONLY (uses twin truth): NBD patterns of one MgO cube at known tilts around its [001] zone axis. Saves data/mgo_nbd_gallery.npz (~15 MB, not committed)."""
import sys, json, math, time, numpy as np
sys.path.insert(0, "."); sys.path.insert(0, "..")
from mlm3 import edmore; edmore.setup()
from autoscript_tem_microscope_client import TemMicroscopeClient
from autoscript_tem_microscope_client.structures import StagePosition, Point, CameraAcquisitionSettings
from autoscript_tem_microscope_client.enumerations import CameraType, ProjectorMode
from mlm3 import zone_axis as za
from tem_twin3.multiscale import fields as fl
from scipy.optimize import minimize
m = TemMicroscopeClient(); m.connect("127.0.0.1", 7524); cfg = m.service.autoscript.server.configuration
S = "MgO_small_cubes"; FULL_WELL, DAMAGE = 2500.0, 1e5
truth = lambda: json.loads(cfg.get_value("twin.mtruth"))["last"]
def set_mag(n):
    mags = list(m.optics.magnification.available_values); m.optics.magnification.value = min(mags, key=lambda v: abs(math.log(v.nominal / n)))
shot = lambda: m.acquisition.acquire_camera_image(CameraType.BM_CETA, 512, 0.2)
flu = lambda t=0.05, n=512: m.acquisition.acquire_camera_image(CameraType.FLUCAM, n, t)
def beam_truth():
    flu(0.01); l = truth(); return np.array(l["centre_nm"], float), float(l["radius_nm"])
m.specimen.stage.absolute_move(StagePosition(z=0.0))
t = za.prepare(m, S, 11); cfg.get_value("twin.lod=meso"); cfg.get_value("twin.diffraction=meso")
m.specimen.stage.absolute_move(StagePosition(z=m.specimen.stage.position.z - t["eucentricZ_um"] * 1e-6))   # truth: eucentric
set_mag(94000); shot(); cx, cy = truth()["centre_nm"]
sp = za.ms.build(S)
ps = [q for q in sp.truth(cx - 1500, cy - 1500, cx + 1500, cy + 1500)["particles"] if q["material"] == "MgO"]
q = min(ps, key=lambda q: math.hypot(q["x_nm"] - cx, q["y_nm"] - cy))
R = np.asarray(q["orientation_matrix"]); st = za.ms.material("MgO").structure
A = np.asarray(st.A, float)
def mis001(ab):
    beam = (fl.stage_rotation(ab[0], ab[1]) @ R).T @ np.array([0, 0, 1.0])
    d = A.T @ np.array([0, 0, 1.0]); return math.acos(min(1, abs(beam @ d) / np.linalg.norm(d)))
best = min((minimize(mis001, x0, method="Nelder-Mead", options=dict(xatol=1e-4, fatol=1e-9)) for x0 in ([0, 0], [3, 3], [-3, -3], [3, -3], [-3, 3])), key=lambda r: r.fun)
a0, b0 = best.x; print("cube %.1f nm; [001] at alpha %.3f beta %.3f deg (residual %.2f mrad); at (0,0): %.1f mrad" % (q["size_nm"]["a"], a0, b0, best.fun * 1e3, mis001([0, 0]) * 1e3))
def centre_stage():
    set_mag(94000)
    for _ in range(3):
        shot(); c = truth()["centre_nm"]; p = m.specimen.stage.position
        m.specimen.stage.absolute_move(StagePosition(x=p.x + (q["x_nm"] - c[0]) * 1.1e-9, y=p.y + (q["y_nm"] - c[1]) * 1.1e-9))
# condense once (intensity does not depend on tilt)
m.specimen.stage.absolute_move(StagePosition(a=math.radians(a0), b=math.radians(b0))); centre_stage()
m.detectors.screen.insert(); m.optics.projector_mode = ProjectorMode.DIFFRACTION; m.optics.spot_size_index = 9
m.optics.camera_length.value = max(m.optics.camera_length.available_values, key=lambda v: v.nominal)
size = lambda v: (setattr(m.optics, "intensity", float(v)), beam_truth()[1])[1]
v0 = min(np.arange(0.40, 0.601, 0.01), key=size); v0 = min(np.arange(v0 - 0.01, v0 + 0.0101, 0.001), key=size)
m.optics.intensity = float(v0)
def beam_on_cube():
    tgt = np.array([q["x_nm"], q["y_nm"]])
    for _ in range(2):
        c0, _ = beam_truth(); b = m.optics.deflectors.beam_shift; st_ = 50e-9
        m.optics.deflectors.beam_shift = Point(b.x + st_, b.y); c1, _ = beam_truth()
        m.optics.deflectors.beam_shift = Point(b.x, b.y + st_); c2, _ = beam_truth()
        J = np.column_stack([c1 - c0, c2 - c0]) / st_; dx, dy = np.linalg.solve(J, tgt - c0)
        m.optics.deflectors.beam_shift = Point(b.x + dx, b.y + dy)
    c, r = beam_truth(); return float(np.hypot(*(c - tgt))), r
# dose: camera length and exposure from Flucam + screen current. Flucam pixel size in diffraction is in 1/m.
LAM_NM = 1.9687e-3
def flu_scale():
    f = flu(0.05); d = f.data.astype(float); px_mrad = f.metadata.binary_result.pixel_size.x * 1e-9 * LAM_NM * 1e3
    b_ = d - np.median(d); mk = b_ > 0.5 * b_.max(); return d.shape[0], px_mrad, math.sqrt(mk.sum() / math.pi)
choice = None
for spot in (9,):
    m.optics.spot_size_index = spot
    v0 = min(np.arange(0.40, 0.601, 0.01), key=size); v0 = min(np.arange(v0 - 0.01, v0 + 0.0101, 0.001), key=size); m.optics.intensity = float(v0)
    cl0 = m.optics.camera_length.value.nominal; n_flu, pxm, r_flu = flu_scale(); cur = m.detectors.screen.measure_current()
    rate0 = cur / 1.602e-19 / (math.pi * (r_flu * 4096 / n_flu) ** 2); field0 = pxm * n_flu
    cls = sorted(v.nominal for v in m.optics.camera_length.available_values)
    ok = [c for c in cls if rate0 * (cl0 / c) ** 2 < 0.3 * DAMAGE and 30.0 <= field0 * cl0 / c]
    print("spot %d: I %.4f, %.3g nA, disc %.2f mrad, field %.1f mrad at %.0f mm, rate %.3g; ok CLs %s" % (spot, v0, cur * 1e9, r_flu * pxm, field0, cl0 * 1e3, rate0, [round(c * 1e3) for c in ok]))
    if ok:
        cl = min(ok, key=lambda c: abs(field0 * cl0 / c - 35.0)); choice = (spot, v0, cl, rate0 * (cl0 / cl) ** 2, field0 * cl0 / cl); break
assert choice, "no safe camera length"
spot, v0, cl, rate, mrad_across = choice
m.optics.spot_size_index = spot; m.optics.intensity = float(v0)
m.optics.camera_length.value = next(v for v in m.optics.camera_length.available_values if v.nominal == cl)
exposure = float(np.clip(0.5 * FULL_WELL * 18 / rate, 0.01, 2.0))
print("CL %.0f mm, %.1f mrad across (flucam), %.3g e/px/s, exposure %.2f s" % (cl * 1e3, mrad_across, rate, exposure))
m.detectors.screen.retract()
settings = CameraAcquisitionSettings(camera_detector=CameraType.BM_CETA, size=1024, exposure_time=exposure, frame_combining=18)
offs = [(da, db) for db in (1.0, 0.0, -1.0) for da in (-1.0, 0.0, 1.0)] + [(0.5, 0.0), (0.0, 0.5), (2.0, 0.0), (0.0, 2.0)]
out = {}
for da, db in offs:
    m.detectors.screen.insert(); m.optics.projector_mode = ProjectorMode.IMAGING
    m.specimen.stage.absolute_move(StagePosition(a=math.radians(a0 + da - 0.5), b=math.radians(b0 + db - 0.5)))   # approach from below
    m.specimen.stage.absolute_move(StagePosition(a=math.radians(a0 + da), b=math.radians(b0 + db)))
    m.detectors.screen.retract(); m.optics.intensity = 0.75; m.optics.spot_size_index = 3; centre_stage()
    m.optics.spot_size_index = spot; m.optics.intensity = float(v0); m.detectors.screen.insert()
    m.optics.projector_mode = ProjectorMode.DIFFRACTION; off, rad = beam_on_cube(); m.detectors.screen.retract()
    pat = m.acquisition.acquire_camera_image_advanced(settings).data.astype(np.float32)
    p = m.specimen.stage.position; mis = mis001([math.degrees(p.a), math.degrees(p.b)]) * 1e3
    print("da %+.1f db %+.1f: true mis %.1f mrad, beam %.1f nm off (r %.1f nm), model %s" % (da, db, mis, off, rad, truth().get("model")))
    out["%+.1f_%+.1f" % (da, db)] = pat; out["mis_%+.1f_%+.1f" % (da, db)] = np.float32(mis)
frames = json.loads(cfg.get_value("twin.camlog"))["frames"]
print("camera: %d frames, overexposed %d, damage %d, max fill %.2f" % (len(frames), sum(f["overexposed"] for f in frames), sum(f["damage_risk"] for f in frames), max(f["full_well_fraction"] for f in frames)))
np.savez_compressed("data/mgo_nbd_gallery.npz", mrad_across=np.float32(mrad_across), a0=a0, b0=b0, **out)
m.optics.projector_mode = ProjectorMode.IMAGING; cfg.get_value("twin.lod=auto"); cfg.get_value("twin.diffraction=progressive")
