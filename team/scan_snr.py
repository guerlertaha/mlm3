"""SNR / search-contrast scan for particle detection (development only: uses twin truth to set z and to count).

    python scan_snr.py 11 7

Per seed (MgO_small_cubes): prepare, put the stage at the true eucentric height (twin.metrics, dev shortcut so the
scan does not depend on lib_tem.eucentric_height), then at 46 kx
  1. sweep C2 intensity with short 0.1 s frames: counts, full-well fraction, illumination flatness;
  2. for a few dose settings x search defoci: detections (lib_tem.find_particles) vs truth count, contrast.
Writes scan_<seed>.json and scan_<seed>.png (montage). Restores intensity 0.75 and twin.lod=auto at the end.
"""
import sys, json, math, time
sys.path.insert(0, "."); sys.path.insert(0, "..")
from mlm3 import edmore; edmore.setup()
import numpy as np
from autoscript_tem_microscope_client import TemMicroscopeClient
from autoscript_tem_microscope_client.structures import StagePosition
from mlm3 import zone_axis as za
import lib_tem as L
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

SAMPLE, MAG, N = "MgO_small_cubes", 46000, 512
INTENSITIES = [0.75, 0.70, 0.65, 0.62, 0.60, 0.58, 0.56, 0.54, 0.52]
DEFOCI_UM = [0.0, -2.0, -4.0, -8.0, -16.0]

m = TemMicroscopeClient(); m.connect("127.0.0.1", 7524); cfg = m.service.autoscript.server.configuration
met = lambda: json.loads(cfg.get_value("twin.metrics"))


def last_frame():
    fr = json.loads(cfg.get_value("twin.camlog")).get("frames", [])
    return fr[-1] if fr else {}


def flatness(im):
    """mean of the outer ring / mean of the centre: < ~0.8 means the beam does not cover the field evenly."""
    n = im.shape[0]; yy, xx = np.mgrid[:n, :n]; r = np.hypot(yy - n / 2, xx - n / 2) / (n / 2)
    return float(im[(r > 0.8) & (r < 0.95)].mean() / max(im[r < 0.3].mean(), 1e-9))


def truth_count(px):
    cx, cy = json.loads(cfg.get_value("twin.mtruth"))["last"]["centre_nm"]; f = N * px * 1e9
    return len([q for q in za.ms.build(SAMPLE).truth(cx - f / 2, cy - f / 2, cx + f / 2, cy + f / 2)["particles"]
                if q["material"] == "MgO"])


def shot_at(defocus_um, t):
    f = m.optics.focusing.tem; f0 = f.defocus
    f.defocus = f0 + defocus_um * 1e-6
    im, px = L.shot(m, N, t)
    f.defocus = f0
    return im, px


for seed in map(int, sys.argv[1:]):
    t_start = time.time()
    m.specimen.stage.absolute_move(StagePosition(z=0.0))
    za.prepare(m, SAMPLE, seed); cfg.get_value("twin.lod=meso")
    err = met()["eucentricZ_um"]
    L.move_rel(m, dz=-err * 1e-6)
    print("seed %d: eucentric error %.2f um -> %.3f um (set from truth)" % (seed, err, met()["eucentricZ_um"]), flush=True)
    L.set_mag(m, MAG)

    # 1. intensity sweep, 0.1 s frames
    sweep = []
    for I in INTENSITIES:
        m.optics.intensity = I
        im, px = shot_at(0.0, 0.1)
        fw = last_frame().get("full_well_fraction", float("nan"))
        row = dict(intensity=I, mean=float(im.mean()), fw_0p1s=fw, flat=flatness(im),
                   overexposed=bool(last_frame().get("overexposed")), damage=bool(last_frame().get("damage_risk")))
        sweep.append(row)
        print("  I %.2f: mean %.1f  full-well(0.1 s) %.4f  flat %.2f" % (I, row["mean"], fw, row["flat"]), flush=True)
        if fw * 10 > 0.5 or row["overexposed"] or row["damage"]:     # 1 s would pass half the full well: stop
            break
    # dose settings: baseline, and the flat intensities whose 1 s frame lands near 5 % and 20 % full well
    flat = [r for r in sweep if r["flat"] > 0.8 and r["fw_0p1s"] * 10 < 0.5]
    pick = lambda target: min(flat, key=lambda r: abs(math.log(max(r["fw_0p1s"] * 10, 1e-6) / target)))["intensity"]
    settings = [(0.75, 1.0)]
    for target in (0.05, 0.20):
        s = (pick(target), 1.0)
        if s not in settings:
            settings.append(s)
    settings.append((0.75, 4.0))                    # more dose by time only (no beam change)
    truth_n = None

    # 2. dose x defocus
    grid, thumbs = [], []
    for I, t in settings:
        m.optics.intensity = I
        for df in DEFOCI_UM:
            im, px = shot_at(df, t)
            fr = last_frame()
            ps = L.find_particles(im, px)
            truth_n = truth_n if truth_n is not None else truth_count(px)
            row = dict(intensity=I, exposure=t, defocus_um=df, detected=len(ps),
                       isolated=sum(p["isolated"] for p in ps), truth=truth_n,
                       full_well=fr.get("full_well_fraction"), overexposed=bool(fr.get("overexposed")),
                       damage=bool(fr.get("damage_risk")), rel_std=float(im.std() / max(im.mean(), 1e-9)),
                       mean=float(im.mean()))
            grid.append(row); thumbs.append((im, ps, row))
            print("  I %.2f t %.1f s df %+5.1f um: detected %2d (iso %2d) / truth %d  fw %.3f  rel.std %.3f" % (
                I, t, df, row["detected"], row["isolated"], truth_n, row["full_well"] or -1, row["rel_std"]), flush=True)

    # montage
    rows, cols = len(settings), len(DEFOCI_UM)
    fig, axs = plt.subplots(rows, cols, figsize=(3 * cols, 3 * rows))
    axs = np.atleast_2d(axs)
    for k, (im, ps, row) in enumerate(thumbs):
        ax = axs[k // cols, k % cols]
        lo, hi = np.percentile(im, [1, 99]); ax.imshow(im, cmap="gray", vmin=lo, vmax=hi)
        for p in ps:
            ax.add_patch(plt.Circle((p["x"], p["y"]), 8, fill=False, color="r" if p["isolated"] else "y"))
        ax.set_title("I %.2f %.0fs df %+.0f: %d/%d" % (row["intensity"], row["exposure"], row["defocus_um"],
                                                     row["detected"], row["truth"]), fontsize=8)
        ax.axis("off")
    fig.tight_layout(); fig.savefig("scan_%d.png" % seed, dpi=90); plt.close(fig)
    json.dump(dict(seed=seed, sweep=sweep, grid=grid, seconds=time.time() - t_start), open("scan_%d.json" % seed, "w"),
              indent=1)
    print("seed %d done in %.0f s" % (seed, time.time() - t_start), flush=True)

m.optics.intensity = 0.75
print("lod:", cfg.get_value("twin.lod=auto"))
