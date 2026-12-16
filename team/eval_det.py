"""Position-based evaluation of lib_tem.find_particles against the twin's per-pixel truth (development only).

    python eval_det.py 11 7            # seeds; MgO_small_cubes, 46 kx, 512 px

Per seed: prepare, stage to the true eucentric height (twin.metrics, dev shortcut), then for each search setting
(exposure x defocus) one frame; truth = twin.mtruth "labels" (class per pixel, 2 = particle) and "instance" (id per
pixel) of that very frame. A detection is a true positive if a truth particle centroid lies within
max(MATCH_MIN_PX, 0.75 * particle diameter) of it (each truth particle matched once).
Writes evaldet_<seed>.json and evaldet_<seed>.png (green = truth, red = TP, yellow = FP, blue x = missed).
"""
import sys, json, math, time, base64
sys.path.insert(0, "."); sys.path.insert(0, "..")
from mlm3 import edmore; edmore.setup()
import numpy as np
from autoscript_tem_microscope_client import TemMicroscopeClient
from autoscript_tem_microscope_client.structures import StagePosition
from mlm3 import zone_axis as za
import lib_tem as L
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

SAMPLE, MAG, N = "MgO_small_cubes", 46000, 512
SETTINGS = [(t, df) for t in (1.0, 4.0) for df in (-4.0, -8.0, -12.0, -16.0)]
MATCH_MIN_PX = 4.0
BORDER = 0.08                  # find_particles ignores the outer 8 %: so does the truth

m = TemMicroscopeClient(); m.connect("127.0.0.1", 7524); cfg = m.service.autoscript.server.configuration
met = lambda: json.loads(cfg.get_value("twin.metrics"))


def truth_maps():
    t = json.loads(cfg.get_value("twin.mtruth")); n = t["n"]
    lab = np.frombuffer(base64.b64decode(t["labels"]), np.uint8).reshape(n, n)
    raw = base64.b64decode(t["instance"])
    inst = np.frombuffer(raw, np.int32 if len(raw) == 4 * n * n else np.int16).reshape(n, n)
    return lab, inst, t["last"]


def truth_particles(lab, inst):
    out = []
    ids = np.unique(inst[lab == 2]); ids = ids[ids != 0]
    for i in ids:
        ys, xs = np.nonzero((inst == i) & (lab == 2))
        if len(xs) == 0:
            continue
        out.append(dict(id=int(i), x=float(xs.mean()), y=float(ys.mean()), area=int(len(xs)),
                        d_px=2 * math.sqrt(len(xs) / math.pi)))
    lo, hi = BORDER * N, (1 - BORDER) * N
    return [p for p in out if lo <= p["x"] <= hi and lo <= p["y"] <= hi]


def match(dets, gts):
    used, tp = set(), []
    for d in sorted(dets, key=lambda d: -d["strength"]):
        best, bd = None, 1e9
        for k, g in enumerate(gts):
            if k in used:
                continue
            r = math.hypot(d["x"] - g["x"], d["y"] - g["y"])
            if r <= max(MATCH_MIN_PX, 0.75 * g["d_px"]) and r < bd:
                best, bd = k, r
        d["tp"] = best is not None
        if best is not None:
            used.add(best); tp.append(bd)
    return len(tp), len(dets) - len(tp), len(gts) - len(used), used, (float(np.mean(tp)) if tp else None)


def shot_at(defocus_um, t):
    f = m.optics.focusing.tem; f0 = f.defocus
    f.defocus = f0 + defocus_um * 1e-6
    im, px = L.shot(m, N, t)
    lab, inst, last = truth_maps()                 # of this frame
    f.defocus = f0
    return im, px, lab, inst


for seed in map(int, sys.argv[1:]):
    t_start = time.time()
    m.specimen.stage.absolute_move(StagePosition(z=0.0))
    za.prepare(m, SAMPLE, seed); cfg.get_value("twin.lod=meso")
    L.move_rel(m, dz=-met()["eucentricZ_um"] * 1e-6)
    L.set_mag(m, MAG)
    rows, panels = [], []
    for t, df in SETTINGS:
        im, px, lab, inst = shot_at(df, t)
        gts = truth_particles(lab, inst)
        dets = L.find_particles(im, px)
        tp, fp, fn, used, mean_err = match(dets, gts)
        prec = tp / max(tp + fp, 1); rec = tp / max(tp + fn, 1)
        row = dict(exposure=t, defocus_um=df, truth=len(gts), detected=len(dets), tp=tp, fp=fp, fn=fn,
                   precision=round(prec, 3), recall=round(rec, 3), mean_match_px=mean_err,
                   truth_d_nm=[round(g["d_px"] * px * 1e9, 1) for g in gts])
        rows.append(row); panels.append((im, lab, gts, dets, used, row))
        print("seed %d  t %.0f s df %+5.1f um: truth %2d  det %2d  TP %2d FP %2d FN %2d  precision %.2f recall %.2f" % (
            seed, t, df, len(gts), len(dets), tp, fp, fn, prec, rec), flush=True)

    cols = 4; r = math.ceil(len(panels) / cols)
    fig, axs = plt.subplots(r, cols, figsize=(4 * cols, 4 * r)); axs = np.atleast_2d(axs)
    for k, (im, lab, gts, dets, used, row) in enumerate(panels):
        ax = axs[k // cols, k % cols]
        lo, hi = np.percentile(im, [1, 99]); ax.imshow(im, cmap="gray", vmin=lo, vmax=hi)
        ax.contour(lab == 2, levels=[0.5], colors="lime", linewidths=0.6)
        for j, g in enumerate(gts):
            if j not in used:
                ax.plot(g["x"], g["y"], "x", color="deepskyblue", ms=7, mew=1.5)
        for d in dets:
            ax.add_patch(plt.Circle((d["x"], d["y"]), 9, fill=False, color="r" if d["tp"] else "y", lw=1.2))
        ax.set_title("%.0fs df %+.0f: TP %d FP %d FN %d" % (row["exposure"], row["defocus_um"], row["tp"], row["fp"],
                                                           row["fn"]), fontsize=9)
        ax.axis("off")
    fig.tight_layout(); fig.savefig("evaldet_%d.png" % seed, dpi=90); plt.close(fig)
    json.dump(dict(seed=seed, rows=rows, seconds=time.time() - t_start), open("evaldet_%d.json" % seed, "w"), indent=1)
    print("seed %d done in %.0f s" % (seed, time.time() - t_start), flush=True)

print("lod:", cfg.get_value("twin.lod=auto"))
