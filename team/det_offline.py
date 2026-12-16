"""Offline detector development on data/*.npz (no twin needed).

    python det_offline.py                  # all detectors, summary per setting and per sample
    python det_offline.py --plot doh       # also overlays for one detector -> offline_<name>.png

Truth: labels == 2 (particle) and instance ids, outer 8 % excluded (as find_particles). A detection is a TP if a
truth centroid lies within max(4 px, 0.75 * diameter); each truth particle matched once.
"""
import sys, json, math, glob, argparse
sys.path.insert(0, "."); sys.path.insert(0, "..")
import numpy as np
from scipy import ndimage as ndi
import lib_tem as L

BORDER, MATCH_MIN_PX = 0.08, 4.0


# ------------------------------------------------------------------ data and scoring
def load(pattern="data/*.npz"):
    out = []
    for f in sorted(glob.glob(pattern)):
        z = np.load(f, allow_pickle=False)
        out.append(dict(file=f, im=z["im"].astype(float), labels=z["labels"], inst=z["inst"], px=float(z["px"]),
                        meta=json.loads(str(z["meta"]))))
    return out


def truth(d):
    lab, inst = d["labels"], d["inst"]; n = lab.shape[0]
    sel = lab == 2
    ids = np.unique(inst[sel]); ids = ids[ids != 0]
    if len(ids) == 0:
        return []
    idx = ndi.center_of_mass(sel, inst, ids); area = ndi.sum(sel, inst, ids)
    lo, hi = BORDER * n, (1 - BORDER) * n
    return [dict(x=c[1], y=c[0], d_px=2 * math.sqrt(a / math.pi)) for c, a in zip(idx, area)
            if lo <= c[1] <= hi and lo <= c[0] <= hi]


def match(dets, gts):
    used = set(); tp = 0
    for dd in sorted(dets, key=lambda q: -q.get("strength", 0)):
        best, bd = None, 1e9
        for k, g in enumerate(gts):
            if k in used:
                continue
            r = math.hypot(dd["x"] - g["x"], dd["y"] - g["y"])
            if r <= max(MATCH_MIN_PX, 0.75 * g["d_px"]) and r < bd:
                best, bd = k, r
        dd["tp"] = best is not None
        if best is not None:
            used.add(best); tp += 1
    return tp, len(dets) - tp, len(gts) - len(used), used


# ------------------------------------------------------------------ detectors
def det_baseline(im, px, sample=None):
    return L.find_particles(im, px)


def _flat(im, px):
    """divide by a broad background (beam profile, thickness), so thresholds are relative contrast."""
    bg = ndi.gaussian_filter(im, 40)
    return im / np.maximum(bg, 1e-9) - 1.0


# equivalent diameter range per specimen (nm), from the twin's truth at 46 kx (p5 / p95 of data/*.npz, widened);
# the sample name is passed to run(), so this is allowed knowledge
SIZE_NM = {"MgO_small_cubes": (6, 30), "Au_on_holey_carbon": (3, 15), "FeOx_core_shell": (8, 25),
           "MgO_cubes_on_lacey": (8, 60), "MgO_Au_ZnO_powder": (6, 70), "Ag_nanoprisms": (10, 80),
           "needles_on_holey": (30, 120), "nanotubes_on_lacey": (10, 60)}


def det_doh(im, px, sample=None, size_nm=None, k=12.0, border=BORDER, line_ratio=0.65, nms_px=10):
    """Blob detector that rejects lines: scale-normalised Hessian at sigmas matched to the particle size.
    A blob has two eigenvalues of the same sign and similar size; a strand edge has one large, one ~0.
    Response = sigma^2 * min(|l1|, |l2|) where sign(l1) == sign(l2) (bright or dark blobs), else 0."""
    if size_nm is None:
        size_nm = SIZE_NM.get(sample, (6, 40))
    g = _flat(im, px)
    n = g.shape[0]
    resp = np.zeros_like(g); best_s = np.zeros_like(g)
    d_px = [s * 1e-9 / px for s in size_nm]
    sigmas = np.geomspace(max(0.8, d_px[0] / 2.8), max(1.0, d_px[1] / 2.8), 5)
    for s in sigmas:
        hxx = ndi.gaussian_filter(g, s, order=(0, 2)); hyy = ndi.gaussian_filter(g, s, order=(2, 0))
        hxy = ndi.gaussian_filter(g, s, order=(1, 1))
        tr = hxx + hyy; disc = np.sqrt(((hxx - hyy) / 2) ** 2 + hxy ** 2)
        l1, l2 = tr / 2 + disc, tr / 2 - disc                  # l1 >= l2
        same = (l1 * l2) > 0
        small, big = np.minimum(np.abs(l1), np.abs(l2)), np.maximum(np.abs(l1), np.abs(l2))
        u = small                                            # ungated: its spread over the frame = noise level
        med = np.median(u); mad = np.median(np.abs(u - med)) / 0.6745 + 1e-12
        z = (u - med) / mad                                  # per-scale significance
        r = np.where(same & (small > line_ratio * big), z, 0.0)
        upd = r > resp; resp[upd] = r[upd]; best_s[upd] = s
    thr = k
    mx = ndi.maximum_filter(resp, size=max(3, int(round(d_px[0]))))
    pk = np.argwhere((resp == mx) & (resp > thr))
    cand = []
    for y, x in pk:
        if min(x, y) < border * n or max(x, y) > (1 - border) * n:
            continue
        cand.append(dict(x=float(x), y=float(y), strength=float(resp[y, x] / thr), d_nm=float(2.8 * best_s[y, x] * px * 1e9)))
    cand.sort(key=lambda q: -q["strength"])
    # non-maximum suppression: the Fresnel fringes of one particle give several maxima; keep the strongest
    r_sup = max(nms_px, 0.6 * d_px[1]) if nms_px is not None else 0.6 * d_px[1]
    out = []
    for q in cand:
        if all(math.hypot(q["x"] - o["x"], q["y"] - o["y"]) > r_sup for o in out):
            out.append(q)
    return out


DETECTORS = {"baseline": det_baseline, "doh": det_doh}


# ------------------------------------------------------------------ evaluation
def evaluate(data, det, **kw):
    rows = []
    for d in data:
        gts = truth(d); dets = det(d["im"], d["px"], d["meta"]["sample"], **kw)
        tp, fp, fn, _ = match(dets, gts)
        rows.append(dict(d["meta"], tp=tp, fp=fp, fn=fn))
    return rows


def summary(rows, key):
    groups = {}
    for r in rows:
        groups.setdefault(key(r), []).append(r)
    out = {}
    for k, rs in sorted(groups.items()):
        tp, fp, fn = (sum(r[q] for r in rs) for q in ("tp", "fp", "fn"))
        p = tp / max(tp + fp, 1); rc = tp / max(tp + fn, 1); f1 = 2 * p * rc / max(p + rc, 1e-9)
        out[k] = (tp, fp, fn, p, rc, f1)
    return out


def show(name, rows):
    print("== %s" % name)
    for title, key in (("setting", lambda r: "t %gs df %+g" % (r["exposure"], r["defocus_um"])),
                       ("sample", lambda r: r["sample"])):
        for k, (tp, fp, fn, p, rc, f1) in summary(rows, key).items():
            print("  %-22s TP %3d FP %4d FN %3d  precision %.2f recall %.2f F1 %.2f" % (k, tp, fp, fn, p, rc, f1))
    tp, fp, fn, p, rc, f1 = summary(rows, lambda r: "all")["all"]
    print("  %-22s TP %3d FP %4d FN %3d  precision %.2f recall %.2f F1 %.2f" % ("ALL", tp, fp, fn, p, rc, f1))


def plot(data, name, det, out):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    cols = 6; r = math.ceil(len(data) / cols)
    fig, axs = plt.subplots(r, cols, figsize=(3 * cols, 3 * r)); axs = np.atleast_2d(axs)
    for k, d in enumerate(data):
        ax = axs[k // cols, k % cols]; im = d["im"]
        lo, hi = np.percentile(im, [1, 99]); ax.imshow(im, cmap="gray", vmin=lo, vmax=hi)
        gts = truth(d); dets = det(d["im"], d["px"], d["meta"]["sample"])
        tp, fp, fn, used = match(dets, gts)
        ax.contour(d["labels"] == 2, levels=[0.5], colors="lime", linewidths=0.5)
        for j, g in enumerate(gts):
            if j not in used:
                ax.plot(g["x"], g["y"], "x", color="deepskyblue", ms=6, mew=1.5)
        for q in dets:
            ax.add_patch(plt.Circle((q["x"], q["y"]), 8, fill=False, color="r" if q["tp"] else "y", lw=1))
        mt = d["meta"]
        ax.set_title("%s s%d %gs %+g: %d/%d/%d" % (mt["sample"][:10], mt["seed"], mt["exposure"], mt["defocus_um"],
                                                   tp, fp, fn), fontsize=7)
        ax.axis("off")
    for k in range(len(data), r * cols):
        axs[k // cols, k % cols].axis("off")
    fig.tight_layout(); fig.savefig(out, dpi=70); plt.close(fig)
    print("wrote", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--plot"); ap.add_argument("--only", nargs="*")
    ap.add_argument("--glob", default="data/*.npz")
    a = ap.parse_args()
    data = load(a.glob)
    print("%d frames" % len(data))
    for name in (a.only or DETECTORS):
        show(name, evaluate(data, DETECTORS[name]))
    if a.plot:
        plot(data, a.plot, DETECTORS[a.plot], "offline_%s.png" % a.plot)


# ------------------------------------------------------------------ elongated objects (needles, nanotubes)
def match_mask(dets, d, dilate_px=3):
    """For elongated truth: a detection is a TP if its point lies on a (dilated) truth particle instance not yet
    matched. Returns tp, fp, fn, used ids. Truth instances whose pixels lie entirely in the outer border are ignored."""
    lab, inst = d["labels"], d["inst"]; n = lab.shape[0]; b = int(BORDER * n)
    sel = lab == 2
    inner = np.zeros_like(sel); inner[b:n - b, b:n - b] = True
    ids = set(np.unique(inst[sel & inner]).tolist()) - {0}
    grown = ndi.grey_dilation(np.where(sel, inst, 0), size=2 * dilate_px + 1)
    used = set(); tp = 0
    for q in sorted(dets, key=lambda q: -q.get("strength", 0)):
        i = int(grown[int(round(q["y"])), int(round(q["x"]))])
        q["tp"] = i in ids and i not in used
        if q["tp"]:
            used.add(i); tp += 1
    return tp, len(dets) - tp, len(ids) - len(used), used


def find_lines(im, px, width_nm=(30, 110), length_nm=(80, 400), k=5.0, straight=0.8, border=BORDER):
    """Straight, finite line segments (needles, nanotubes): ridge response of the Hessian at scales matched to the
    width (one large eigenvalue, the other small), threshold k (median/MAD), connected components, kept if their
    length is in length_nm and they are straight (major axis / skeleton-free proxy: filled-bbox elongation).
    Lacey/holey carbon edges are long and curved, so length and straightness reject most of them."""
    from skimage.measure import label, regionprops
    g = im / np.maximum(ndi.gaussian_filter(im, 40), 1e-9) - 1.0
    n = g.shape[0]; c0 = (n - 1) / 2
    w_px = [w * 1e-9 / px for w in width_nm]
    resp = np.zeros_like(g)
    for s in np.geomspace(max(0.7, w_px[0] / 2.5), max(0.8, w_px[1] / 2.5), 4):
        hxx = ndi.gaussian_filter(g, s, order=(0, 2)); hyy = ndi.gaussian_filter(g, s, order=(2, 0))
        hxy = ndi.gaussian_filter(g, s, order=(1, 1))
        tr = hxx + hyy; disc = np.sqrt(((hxx - hyy) / 2) ** 2 + hxy ** 2)
        l1, l2 = tr / 2 + disc, tr / 2 - disc
        big = np.maximum(np.abs(l1), np.abs(l2)); small = np.minimum(np.abs(l1), np.abs(l2))
        med = np.median(big); mad = np.median(np.abs(big - med)) / 0.6745 + 1e-12
        r = np.where(small < 0.4 * big, (big - med) / mad, 0.0)
        resp = np.maximum(resp, r)
    lab = label(resp > k)
    out = []
    for p in regionprops(lab, intensity_image=resp):
        L_nm = p.major_axis_length * px * 1e9
        if not (length_nm[0] <= L_nm <= length_nm[1]):
            continue
        elong = p.major_axis_length / max(p.minor_axis_length, 1.0)
        fill = p.area / max(p.major_axis_length * max(p.minor_axis_length, 1.0), 1.0)
        if elong < 3.0 or fill < straight * 0.5:
            continue
        coords = p.coords; j = int(np.argmax(resp[coords[:, 0], coords[:, 1]]))
        cy, cx = p.centroid
        # the point on the segment nearest its centroid (a curved blob's centroid can lie off it)
        k2 = int(np.argmin((coords[:, 0] - cy) ** 2 + (coords[:, 1] - cx) ** 2)); y, x = coords[k2]
        if min(x, y) < border * n or max(x, y) > (1 - border) * n:
            continue
        out.append(dict(x=float(x), y=float(y), length_nm=float(L_nm), angle_deg=float(np.degrees(p.orientation)),
                        strength=float(p.intensity_mean), r_px=math.hypot(x - c0, y - c0)))
    return sorted(out, key=lambda q: -q["strength"])


def find_tubes(im, px, sigma_px=1.0, k=4.0, strand_k=6.0, min_len_nm=200.0, gap_px=6, border=BORDER):
    """Nanotubes at 46 kx: perfectly straight, ~1 px wide dark lines crossing holes and strands.
    1. flatten; 2. thin dark-ridge response (largest Hessian eigenvalue > 0, other small) at sigma_px, z-score;
    3. mask thick structures (carbon strands: strong response at 3x sigma, dilated); 4. probabilistic Hough on the
    remaining thin ridges; keep segments >= min_len_nm. Returns segments with their midpoint (x, y)."""
    from skimage.transform import probabilistic_hough_line
    g = im / np.maximum(ndi.gaussian_filter(im, 40), 1e-9) - 1.0
    n = g.shape[0]; c0 = (n - 1) / 2

    def ridge(s):
        hxx = ndi.gaussian_filter(g, s, order=(0, 2)); hyy = ndi.gaussian_filter(g, s, order=(2, 0))
        hxy = ndi.gaussian_filter(g, s, order=(1, 1))
        tr = hxx + hyy; disc = np.sqrt(((hxx - hyy) / 2) ** 2 + hxy ** 2)
        l1, l2 = tr / 2 + disc, tr / 2 - disc            # dark line: l1 large positive, l2 ~ 0
        r = np.where((l1 > 0) & (np.abs(l2) < 0.5 * l1), l1, 0.0)
        rp = r[r > 0]; med = np.median(rp); mad = np.median(np.abs(rp - med)) / 0.6745 + 1e-12
        return np.where(r > 0, (r - med) / mad, -9.0)

    thin = ridge(sigma_px)
    thick = np.abs(ndi.gaussian_filter(g, 3 * sigma_px) - ndi.gaussian_filter(g, 12 * sigma_px))
    tm = np.median(thick); tmad = np.median(np.abs(thick - tm)) / 0.6745 + 1e-12
    strands = ndi.binary_dilation((thick - tm) / tmad > strand_k, iterations=3)
    mask = (thin > k) & ~strands
    L_px = min_len_nm * 1e-9 / px
    segs = probabilistic_hough_line(mask, threshold=10, line_length=int(L_px), line_gap=gap_px, rng=0)
    out = []
    for (x0, y0), (x1, y1) in segs:
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        if min(x, y) < border * n or max(x, y) > (1 - border) * n:
            continue
        ln = math.hypot(x1 - x0, y1 - y0)
        out.append(dict(x=float(x), y=float(y), length_nm=ln * px * 1e9, strength=float(ln),
                        seg=((x0, y0), (x1, y1)), r_px=math.hypot(x - c0, y - c0)))
    # merge collinear duplicates: keep the longest per 15 px midpoint neighbourhood
    out.sort(key=lambda q: -q["strength"]); keep = []
    for q in out:
        if all(math.hypot(q["x"] - o["x"], q["y"] - o["y"]) > 15 for o in keep):
            keep.append(q)
    return keep


def find_tubes2(im, px, sigma_px=1.0, k=3.0, peak_z=8.0, strand_k=6.0, min_len_nm=150.0, max_gap_px=10,
                border=BORDER, n_peaks=5):
    """Like find_tubes, but a full Hough transform with a significance test: a straight tube collects many votes
    on one line, noise spreads evenly. Accumulator z-score (median/MAD over the accumulator) > peak_z, then the
    longest run of supporting pixels (within 1.5 px of the line, gaps <= max_gap_px) must be >= min_len_nm."""
    from skimage.transform import hough_line, hough_line_peaks
    g = im / np.maximum(ndi.gaussian_filter(im, 40), 1e-9) - 1.0
    n = g.shape[0]; c0 = (n - 1) / 2
    hxx = ndi.gaussian_filter(g, sigma_px, order=(0, 2)); hyy = ndi.gaussian_filter(g, sigma_px, order=(2, 0))
    hxy = ndi.gaussian_filter(g, sigma_px, order=(1, 1))
    tr = hxx + hyy; disc = np.sqrt(((hxx - hyy) / 2) ** 2 + hxy ** 2)
    l1, l2 = tr / 2 + disc, tr / 2 - disc
    r = np.where((l1 > 0) & (np.abs(l2) < 0.5 * l1), l1, 0.0)
    rp = r[r > 0]; med = np.median(rp); thin = np.where(r > 0, (r - med) / (np.median(np.abs(rp - med)) / 0.6745 + 1e-12), -9.0)
    thick = np.abs(ndi.gaussian_filter(g, 3 * sigma_px) - ndi.gaussian_filter(g, 12 * sigma_px))
    tm = np.median(thick); strands = ndi.binary_dilation((thick - tm) / (np.median(np.abs(thick - tm)) / 0.6745 + 1e-12)
                                                         > strand_k, iterations=3)
    mask = (thin > k) & ~strands
    b = int(border * n); mask[:b] = mask[-b:] = False; mask[:, :b] = mask[:, -b:] = False
    H, th, rho = hough_line(mask, theta=np.linspace(-np.pi / 2, np.pi / 2, 360, endpoint=False))
    Hm = np.median(H[H > 0]) if (H > 0).any() else 0.0
    Hs = np.median(np.abs(H[H > 0] - Hm)) / 0.6745 + 1e-9 if (H > 0).any() else 1.0
    ys, xs = np.nonzero(mask)
    out = []
    for votes, ang, dist in zip(*hough_line_peaks(H, th, rho, num_peaks=n_peaks, min_distance=9, min_angle=5)):
        z = (votes - Hm) / Hs
        if z < peak_z:
            continue
        dperp = xs * np.cos(ang) + ys * np.sin(ang) - dist
        on = np.abs(dperp) < 1.5
        if on.sum() < 5:
            continue
        t = -xs[on] * np.sin(ang) + ys[on] * np.cos(ang); o = np.argsort(t); ts = t[o]
        runs = np.split(np.arange(len(ts)), np.nonzero(np.diff(ts) > max_gap_px)[0] + 1)
        best = max(runs, key=lambda rr: ts[rr[-1]] - ts[rr[0]])
        ln = ts[best[-1]] - ts[best[0]]
        if ln * px * 1e9 < min_len_nm:
            continue
        sel = o[best]; x, y = float(xs[on][sel].mean()), float(ys[on][sel].mean())
        fill = len(best) / max(ln, 1.0)
        # mean ridge z sampled along the segment (1 px steps), robust to the mask threshold
        tt = np.arange(ts[best[0]], ts[best[-1]] + 1)
        cx, cy = dist * np.cos(ang), dist * np.sin(ang)
        sx, sy = cx - tt * np.sin(ang), cy + tt * np.cos(ang)
        ok = (sx >= 0) & (sx < n - 1) & (sy >= 0) & (sy < n - 1)
        prof = ndi.map_coordinates(np.maximum(ndi.maximum_filter(thin, 3), -1), [sy[ok], sx[ok]], order=1)
        out.append(dict(x=x, y=y, length_nm=ln * px * 1e9, strength=float(z), fill=float(fill),
                        contrast=float(np.median(prof)) if len(prof) else 0.0, angle_deg=float(np.degrees(ang)),
                        r_px=math.hypot(x - c0, y - c0)))
    return sorted(out, key=lambda q: -q["strength"])
