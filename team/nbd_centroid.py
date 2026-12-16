"""Offline (no twin): does the intensity-weighted centroid of the off-centre reflections track the tilt offset?
    python nbd_centroid.py [data/mgo_nbd_gallery.npz]
Assumes the 1024 px BM-Ceta frame spans the same angle as the Flucam field stored in the file (mrad_across)."""
import sys, numpy as np
from scipy import ndimage as ndi
z = np.load(sys.argv[1] if len(sys.argv) > 1 else "data/mgo_nbd_gallery.npz")
mr_px = float(z["mrad_across"]) / 1024
rows = []
for k in sorted(k for k in z.files if k[0] in "+-"):
    p = z[k].astype(float); s = ndi.gaussian_filter(p, 2); c = np.array(np.unravel_index(np.argmax(s), s.shape), float)
    bg = ndi.median_filter(p[::4, ::4], 15).repeat(4, 0).repeat(4, 1)[:p.shape[0], :p.shape[1]]
    r = ndi.gaussian_filter(p - bg, 3); yy, xx = np.indices(p.shape); r[np.hypot(yy - c[0], xx - c[1]) < 60] = 0
    mx = (r == ndi.maximum_filter(r, 40)) & (r > 0.02 * r.max()); pk = np.argwhere(mx); I = r[mx]
    d = pk - c; dist = np.hypot(*d.T) * mr_px; sel = dist < 16
    w = I[sel] / I[sel].sum(); cen = (w[:, None] * d[sel]).sum(0) * mr_px
    da, db = (float(v) for v in k.split("_")); rows.append((da, db, float(z["mis_" + k]), cen[0], cen[1]))
    print("%+.1f %+.1f  mis %5.1f mrad  centroid (%+.2f, %+.2f) mrad  spots at %s mrad" % (da, db, rows[-1][2], cen[0], cen[1], np.round(np.sort(dist[sel]), 1)))
X = np.array([[a, b, 1] for a, b, *_ in rows]); Y = np.array([[r[3], r[4]] for r in rows])
coef, *_ = np.linalg.lstsq(X, Y, rcond=None); pred = X @ coef
print("R2 (dy, dx):", (1 - ((Y - pred) ** 2).sum(0) / ((Y - Y.mean(0)) ** 2).sum(0)).round(2))
