"""PRACTICE (truth only for checking): what does the Flucam show of a focused spot-9 beam in TEM imaging mode, and how
do Flucam coordinates relate to the BM-Ceta image (where the centred particle is)?   python nbd_beam_test.py [seed]"""
import sys, json, math, numpy as np
sys.path.insert(0, ".")
from mlm3 import edmore; edmore.setup()
from mlm3 import zone_axis as za
from autoscript_tem_microscope_client.structures import StagePosition, Point
from autoscript_tem_microscope_client.enumerations import CameraType, ProjectorMode
SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 11
m = za.connect(); cfg = m.service.autoscript.server.configuration
truth = lambda: json.loads(cfg.get_value("twin.mtruth"))["last"]
t = za.prepare(m, "MgO_small_cubes", SEED); cfg.get_value("twin.lod=meso")
def set_mag(n):
    mags = list(m.optics.magnification.available_values); m.optics.magnification.value = min(mags, key=lambda v: abs(math.log(v.nominal / n)))
def lit(a):
    a = a.astype(float); b = a - np.median(a); pk = np.percentile(b, 99.95)
    if pk <= 0: return None
    ys, xs = np.nonzero(b > 0.5 * pk)
    return np.array([ys.mean(), xs.mean()]), math.sqrt(len(xs) / math.pi)
try:
    m.specimen.stage.absolute_move(StagePosition(z=m.specimen.stage.position.z - t["eucentricZ_um"] * 1e-6))
    m.detectors.screen.insert()
    for mag in (94000, 245000, 410000, 660000):
        set_mag(mag)
        m.optics.spot_size_index = 9
        for I in (0.40, 0.45, 0.459, 0.47, 0.50, 0.60):
            m.optics.intensity = I
            f = m.acquisition.acquire_camera_image(CameraType.FLUCAM, 512, 0.05)
            tr = truth(); fpx = f.metadata.binary_result.pixel_size.x
            r = lit(f.data)
            if r is None:
                print(mag, I, "no beam"); continue
            (cy, cx), rad = r
            print("mag %6d I %.3f: flucam px %.3g m, lit centre (%.0f, %.0f) r %.1f px = %.1f nm | truth beam centre %s r %.1f nm, view centre?" % (
                mag, I, fpx, cy, cx, rad, rad * fpx * 1e9, np.round(tr.get("centre_nm"), 1), tr.get("radius_nm", float("nan"))))
    # flucam vs BM-Ceta: stage moves the specimen; compare a BM-Ceta frame and a Flucam frame at spread beam
    set_mag(245000); m.optics.spot_size_index = 3; m.optics.intensity = 0.75
    m.detectors.screen.retract(); b = m.acquisition.acquire_camera_image(CameraType.BM_CETA, 512, 0.5); tb = truth(); m.detectors.screen.insert()
    f = m.acquisition.acquire_camera_image(CameraType.FLUCAM, 512, 0.5); tf = truth()
    print("BM-Ceta px %.3g centre_nm %s field %s | Flucam px %.3g centre_nm %s field %s kind %s" % (
        b.metadata.binary_result.pixel_size.x, tb.get("centre_nm"), tb.get("field_nm"), f.metadata.binary_result.pixel_size.x,
        tf.get("centre_nm"), tf.get("field_nm"), tf.get("kind")))
    np.savez_compressed("data/beam_test.npz", bm=b.data, flu=f.data)
finally:
    cfg.get_value("twin.lod=auto"); m.optics.spot_size_index = 3; m.optics.intensity = 0.75
