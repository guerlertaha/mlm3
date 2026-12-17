"""Laue-circle zone-axis estimator (pc1), material-independent. No twin truth.

Geometry (TEM1 Ex3 / Lecture G21): a crystal whose zone axis is tilted by phi (vector, rad) from the beam has its
ZOLZ cut by the Ewald sphere along a circle through the origin 000 with centre phi (in angle units; radius |phi|).
Excited spots p (angle vectors from 000) lie near it: |p|^2 = 2 p.c, linear in c -> weighted least squares.
"""
import numpy as np
from scipy import ndimage as ndi


def central_beam(p):
    s = ndi.gaussian_filter(p, 2)
    r0 = np.array(np.unravel_index(np.argmax(s), s.shape), float)
    y0, x0 = int(r0[0]), int(r0[1]); w = 12
    sub = p[max(0, y0 - w):y0 + w + 1, max(0, x0 - w):x0 + w + 1].astype(float)
    sub = np.clip(sub - 0.5 * sub.max(), 0, None); yy, xx = np.indices(sub.shape)
    return np.array([max(0, y0 - w) + (yy * sub).sum() / sub.sum(), max(0, x0 - w) + (xx * sub).sum() / sub.sum()])


def find_spots(p, T, mpp, disc_mrad=0.7, k=6.0, excl_mrad=4.0, max_spots=60):
    """Diffracted spots: top-hat of the smoothed pattern, local maxima, z > k (robust), outside excl_mrad of T.
    Returns positions (rows, cols) and integrated intensities (disc sum minus local background)."""
    r_disc = max(2.0, disc_mrad / mpp)
    s = ndi.gaussian_filter(p.astype(float), max(1.0, r_disc / 2))
    th = s - ndi.grey_opening(s, size=int(8 * r_disc) | 1)
    med = np.median(th); mad = np.median(np.abs(th - med)) / 0.6745 + 1e-12
    z = (th - med) / mad
    pk = (z == ndi.maximum_filter(z, size=int(3 * r_disc) | 1)) & (z > k)
    ys, xs = np.nonzero(pk)
    d = np.hypot(ys - T[0], xs - T[1]) * mpp
    keep = d > excl_mrad
    ys, xs = ys[keep], xs[keep]
    n = p.shape[0]; ri = int(np.ceil(1.5 * r_disc)); ro = ri + 4
    pts, I = [], []
    for y, x in zip(ys, xs):
        if not (ro <= y < n - ro and ro <= x < n - ro):
            continue
        sub = p[y - ro:y + ro + 1, x - ro:x + ro + 1].astype(float)
        yy, xx = np.indices(sub.shape); dd = np.hypot(yy - ro, xx - ro)
        bg = np.median(sub[dd > ri + 1])
        pts.append((float(y), float(x))); I.append(float((sub[dd <= ri] - bg).sum()))
    pts, I = np.array(pts).reshape(-1, 2), np.array(I)
    o = np.argsort(-I)[:max_spots]
    return pts[o], I[o]


def lattice_origin(pts, T, mpp, min_mrad=3.0):
    """Lattice node nearest T: two shortest independent difference vectors of the spots as basis, the spots' common
    sub-lattice offset (circular mean of fractional parts) relative to T. Returns origin (rows, cols), basis or None."""
    if len(pts) < 3:
        return T, None
    D = (pts[:, None, :] - pts[None, :, :]).reshape(-1, 2)
    L = np.hypot(*D.T); D = D[(L * mpp > min_mrad)]; L = np.hypot(*D.T)
    if len(D) < 2:
        return T, None
    a = D[np.argmin(L)]
    cosang = np.abs(D @ a) / (np.hypot(*D.T) * np.hypot(*a) + 1e-9)
    cand = D[cosang < 0.95]
    if len(cand) == 0:
        return T, None
    b = cand[np.argmin(np.hypot(*cand.T))]
    B = np.array([a, b]).T
    fr = np.linalg.solve(B, (pts - T).T).T
    ang = 2 * np.pi * fr
    mean = np.arctan2(np.sin(ang).mean(0), np.cos(ang).mean(0)) / (2 * np.pi)
    return T + B @ mean, B


def laue_fit(P, w, n_iter=10):
    """Circle through the origin, |p|^2 = 2 p.c, weighted + iteratively reweighted (Cauchy on the radial residual).
    P: angle vectors (mrad, N x 2). Returns c (mrad), residual (mrad), inlier weights."""
    w = np.asarray(w, float).copy(); ww = w.copy()
    c = np.zeros(2)
    for _ in range(n_iter):
        A = 2 * P * np.sqrt(ww)[:, None]; y = (P ** 2).sum(1) * np.sqrt(ww)
        c, *_ = np.linalg.lstsq(A, y, rcond=None)
        r = np.hypot(*(P - c).T) - np.hypot(*c)                       # radial residual, mrad
        sc = max(1.0, 1.4826 * np.median(np.abs(r)))
        ww = w / (1 + (r / sc) ** 2)
    r = np.hypot(*(P - c).T) - np.hypot(*c)
    return c, float(np.sqrt(np.average(r ** 2, weights=ww))), ww


def laue_tilt(p, mpp, origin="lattice", log=None):
    """Tilt vector from the beam to the zone axis (mrad, pattern frame: (rows, cols)), from one NBD pattern.
    origin='lattice' uses the spot lattice's node nearest the central beam (the twin offsets the spots from the
    transmitted disc by the beam tilt), 'beam' the transmitted disc. Returns dict(c, T, O, n, res) or None."""
    T = central_beam(p)
    pts, I = find_spots(p, T, mpp)
    if len(pts) < 3:
        return None
    O = T
    if origin == "lattice":
        O, _ = lattice_origin(pts, T, mpp)
    P = (pts - O) * mpp
    c, res, ww = laue_fit(P, np.sqrt(np.clip(I, 0, None)))
    return dict(c=c, T=T, O=O, tau_px=O - T, n=len(pts), res=res, radius=float(np.hypot(*c)))


LAM_NM = 1.9687e-3


def node_intensities(p, O, B, mpp, r_disc_px, n_max=8):
    """Integrated intensity at every lattice node O + B (i, j) inside the pattern (except 000): (G angle vectors
    in mrad (N x 2), I (N,))."""
    n = p.shape[0]; ri = int(np.ceil(1.5 * r_disc_px)); ro = ri + 4
    G, I = [], []
    for i in range(-n_max, n_max + 1):
        for j in range(-n_max, n_max + 1):
            if i == 0 and j == 0:
                continue
            y, x = O + B @ np.array([i, j], float)
            y0, x0 = int(round(y)), int(round(x))
            if not (ro <= y0 < n - ro and ro <= x0 < n - ro):
                continue
            sub = p[y0 - ro:y0 + ro + 1, x0 - ro:x0 + ro + 1].astype(float)
            yy, xx = np.indices(sub.shape); dd = np.hypot(yy - ro, xx - ro)
            bg = np.median(sub[dd > ri + 1])
            G.append(((y - O[0]) * mpp, (x - O[1]) * mpp)); I.append(float((sub[dd <= ri] - bg).sum()))
    return np.array(G).reshape(-1, 2), np.array(I)


def laue_tilt2(p, mpp, span=120.0, step=1.0, widths=(0.02, 0.04, 0.08, 0.16), log=None):
    """Tilt vector (mrad, pattern frame) from the intensities at all lattice nodes: s_g = g.phi - lam g^2/2
    (angles: g_ang = lam g), predicted I ~ exp(-(s/w)^2) for the unknown thickness (width w, nm^-1); phi by grid
    search maximising the correlation with sqrt(measured I), then refined around the best cell."""
    T = central_beam(p)
    pts, I0 = find_spots(p, T, mpp)
    if len(pts) < 2:
        return None
    O, B = lattice_origin(pts, T, mpp)
    if B is None:
        return None
    G, I = node_intensities(p, O, B, mpp, max(2.0, 0.7 / mpp))
    if len(G) < 4:
        return None
    y = np.sqrt(np.clip(I, 0, None)); y = (y - y.mean()) / (y.std() + 1e-12)
    g = G * 1e-3 / LAM_NM                                        # nm^-1
    g2 = (g ** 2).sum(1)
    best = (-2, None, None)
    for st, sp, c0 in ((step * 3, span, np.zeros(2)), (step / 3, 4 * step, None)):
        c0 = best[1] if c0 is None else c0
        ax = np.arange(-sp, sp + st / 2, st)
        PH = (c0[None, :] + np.stack(np.meshgrid(ax, ax, indexing="ij"), -1).reshape(-1, 2)) * 1e-3   # rad
        S = PH @ g.T - LAM_NM * g2[None, :] / 2                        # (n_phi, n_nodes) nm^-1
        for w in widths:
            M = np.exp(-(S / w) ** 2)
            M = (M - M.mean(1, keepdims=True)) / (M.std(1, keepdims=True) + 1e-12)
            r = M @ y / len(y)
            k = int(np.argmax(r))
            if r[k] > best[0]:
                best = (float(r[k]), PH[k] * 1e3, w)
    return dict(c=best[1], corr=best[0], width=best[2], T=T, O=O, B=B, n_nodes=len(G), n_spots=len(pts))


def radial_flatten(p, T):
    """Subtract the azimuthal median at each radius around T (removes amorphous rings and the diffuse halo)."""
    yy, xx = np.indices(p.shape); r = np.hypot(yy - T[0], xx - T[1]).astype(int)
    pf = p.astype(float).ravel(); rf = r.ravel()
    order = np.argsort(rf, kind="stable"); rs = rf[order]; vs = pf[order]
    edges = np.r_[0, np.nonzero(np.diff(rs))[0] + 1, len(rs)]
    med = np.zeros(rs.max() + 1)
    for a, b in zip(edges[:-1], edges[1:]):
        med[rs[a]] = np.median(vs[a:b])
    return p - med[r]


def clean_spots(p, mpp, rel=0.1, k=8.0):
    T = central_beam(p)
    q = radial_flatten(p, T)
    pts, I = find_spots(q, T, mpp, k=k)
    if len(I):
        keep = I > rel * I.max(); pts, I = pts[keep], I[keep]
    return T, pts, I


def friedel_origin(pts, T, mpp, tol_mrad=1.5, max_off_mrad=6.0):
    """Origin = mean midpoint of spot pairs (g, -g) whose midpoint lies within max_off_mrad of T and which agree
    within tol_mrad. Falls back to T."""
    mids = []
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            mmid = (pts[i] + pts[j]) / 2
            if np.hypot(*(mmid - T)) * mpp < max_off_mrad and np.hypot(*(pts[i] - pts[j])) * mpp > 4:
                mids.append(mmid)
    if not mids:
        return T, 0
    mids = np.array(mids); med = np.median(mids, 0)
    ok = np.hypot(*(mids - med).T) * mpp < tol_mrad
    return (mids[ok].mean(0) if ok.any() else med), int(ok.sum())


def laue_tilt3(p, mpp):
    """Ring-free spots, Friedel origin, circle through the origin (|p|^2 = 2 p.c). Returns dict(c (mrad, rows/cols),
    tau (origin - beam, mrad), n, flat, pairs) or None."""
    T, pts, I = clean_spots(p, mpp)
    if len(pts) < 2:
        return None
    O, npair = friedel_origin(pts, T, mpp)
    P = (pts - O) * mpp
    c, res, _ = laue_fit(P, np.sqrt(np.clip(I, 1e-9, None)), n_iter=5)
    M = (P * I[:, None]).T @ P; w = np.linalg.eigvalsh(M)
    return dict(c=c, tau=(O - T) * mpp, n=len(pts), res=res, flat=float(w[0] / (w[1] + 1e-12)), pairs=npair)
