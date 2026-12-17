"""General NBD orientation estimator (pc2), any crystal: Au, Ag, MgO, ZnO, Fe2O3, graphite, hBN, ...

Model (as a thin particle, two-beam per reflection): crystal orientation R (crystal Cartesian -> beam frame: x right,
y up on the camera, z along the beam). Reflection g (1/nm, crystal frame) -> gb = R g; excitation error
s = -(gb_z + tau . gb_xy + lam |g|^2 / 2); intensity I = |q|^2 sin^2(pi t gam) / |gam|^2, gam = sqrt(s^2 + q^2),
q = sigma |V_g| / pi. Spot position on the camera: the lattice origin C + gb_xy / pxi (rows down: row = C_r - gy / pxi).
The transmitted disc T does not move with the beam tilt tau; C - T = tau / mrad_per_px.

Steps: spots (top-hat peaks) -> lattice origin C from Friedel pairs (midpoint vote) -> coarse search over beam
directions (sphere grid) x in-plane angle (polar gather) -> local refinement of R (and t) on the spot-sum map ->
zone axis [uvw] (|u|,|v|,|w| <= 3) nearest to the beam -> y = its tilt off the beam (mrad, camera x right / y up)."""
import itertools, math
import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import minimize

LAM_NM = 1.9687e-3                      # 300 kV
SIGMA = 6.526e-3                        # interaction constant at 300 kV, 1/(V nm)
MAX_INDEX = 3
_MAT = {}


# Crystallography written out by hand (public literature values; no twin library inside a run, rule pc1/Taha/Erkin
# 2026-12-17_0430). a, c in Angstrom; atoms in fractional coordinates of the full cell.
_FCC = [(0, 0, 0), (0, .5, .5), (.5, 0, .5), (.5, .5, 0)]
_RC = [(0, 0, 0), (2 / 3, 1 / 3, 1 / 3), (1 / 3, 2 / 3, 2 / 3)]         # rhombohedral centring (hex setting)


def _hematite():
    z, x = 0.3553, 0.306
    fe = [(0, 0, z), (0, 0, -z), (0, 0, .5 + z), (0, 0, .5 - z)]
    o = [(x, 0, .25), (0, x, .25), (-x, -x, .25), (-x, 0, .75), (0, -x, .75), (x, x, .75)]
    at = [("Fe", tuple(np.add(p, t) % 1)) for p in fe for t in _RC] + [("O", tuple(np.add(p, t) % 1)) for p in o for t in _RC]
    return dict(kind="hex", a=5.036, c=13.749, atoms=at)


CRYSTALS = {
    "Au": dict(kind="cubic", a=4.078, atoms=[("Au", p) for p in _FCC]),
    "Ag": dict(kind="cubic", a=4.086, atoms=[("Ag", p) for p in _FCC]),
    "MgO": dict(kind="cubic", a=4.212, atoms=[("Mg", p) for p in _FCC] + [("O", tuple(np.add(p, .5) % 1)) for p in _FCC]),
    "FeO": dict(kind="cubic", a=4.332, atoms=[("Fe", p) for p in _FCC] + [("O", tuple(np.add(p, .5) % 1)) for p in _FCC]),
    "ZnO": dict(kind="hex", a=3.250, c=5.207, atoms=[("Zn", (1 / 3, 2 / 3, 0)), ("Zn", (2 / 3, 1 / 3, .5)),
                                                    ("O", (1 / 3, 2 / 3, .382)), ("O", (2 / 3, 1 / 3, .882))]),
    "graphite": dict(kind="hex", a=2.464, c=6.711, atoms=[("C", (0, 0, .25)), ("C", (0, 0, .75)),
                                                         ("C", (1 / 3, 2 / 3, .25)), ("C", (2 / 3, 1 / 3, .75))]),
    "hBN": dict(kind="hex", a=2.504, c=6.661, atoms=[("B", (1 / 3, 2 / 3, .25)), ("B", (2 / 3, 1 / 3, .75)),
                                                    ("N", (2 / 3, 1 / 3, .25)), ("N", (1 / 3, 2 / 3, .75))]),
    "Fe2O3_hematite": _hematite(),
}
Z = dict(B=5, C=6, N=7, O=8, Mg=12, Fe=26, Zn=30, Ag=47, Au=79)
A0 = 0.529177                                # Bohr radius, Angstrom


def f_electron(el, s):
    """Electron scattering factor (Angstrom) of a neutral atom from the Moliere screened Coulomb potential (three
    Yukawa terms, Thomas-Fermi radius R = 0.885 a0 Z^(-1/3)): f = 2 Z / a0 sum_i a_i / (q^2 + (b_i / R)^2),
    q = 4 pi s, s = sin(theta)/lambda in 1/Angstrom."""
    z = Z[el]; R = 0.885 * A0 * z ** (-1 / 3)
    q2 = (4 * math.pi * s) ** 2
    return 2 * z / A0 * sum(a / (q2 + (b / R) ** 2) for a, b in ((0.35, 0.3), (0.55, 1.2), (0.10, 6.0)))


def lattice(c):
    if c["kind"] == "cubic":
        return np.eye(3) * c["a"]
    a, cc = c["a"], c["c"]
    return np.array([[a, 0, 0], [-a / 2, a * math.sqrt(3) / 2, 0], [0, 0, cc]])


def material(name, B_dw=0.5):
    """Reflections (hkl, G 1/nm crystal frame, |g|, q 1/nm), direct lattice (nm) and zone axes |uvw| <= 3."""
    if name in _MAT:
        return _MAT[name]
    c = CRYSTALS[name]
    A = lattice(c)                                            # rows: direct vectors, Angstrom
    Bm = np.linalg.inv(A).T                                   # rows: reciprocal vectors, 1/Angstrom
    B = Bm * 10.0; Anm = A / 10.0
    n = [int(math.ceil(11.5 / np.linalg.norm(b))) for b in B]
    hkl = np.array([h for h in itertools.product(*[range(-k, k + 1) for k in n]) if any(h)], float)
    G = hkl @ B; g = np.linalg.norm(G, axis=1)
    keep = g <= 11.5
    hkl, G, g = hkl[keep], G[keep], g[keep]
    s = g / 20.0                                              # sin(theta)/lambda in 1/Angstrom = g/2, g in 1/nm -> /10
    F = np.zeros(len(g), complex)
    for el, fr in c["atoms"]:
        F += f_electron(el, s) * np.exp(2j * math.pi * (hkl @ np.asarray(fr, float)))
    vol = abs(np.linalg.det(A))
    V = np.abs(F) * 47.878 / vol * np.exp(-B_dw * s * s)     # |V_g| in volts (non-relativistic constant)
    keep = V > 0.05 * V.max()
    hkl, G, g, V = hkl[keep], G[keep], g[keep], V[keep]
    q = SIGMA * V / math.pi                                   # 1 / extinction distance (SIGMA relativistic)
    zones = []
    for uvw in itertools.product(range(-MAX_INDEX, MAX_INDEX + 1), repeat=3):
        if any(uvw) and math.gcd(*[abs(v) for v in uvw]) == 1 and next(v for v in uvw if v) > 0:
            d = Anm.T @ np.array(uvw, float); zones.append((uvw, d / np.linalg.norm(d)))
    _MAT[name] = dict(hkl=hkl, G=G, g=g, q=q, A=Anm, B=B, zones=zones, name=name)
    return _MAT[name]


def intensities(Gb, g, q, t, tau_mrad=(0.0, 0.0), n_t=8):
    """Two-beam intensities averaged over thicknesses up to t (a particle has thin columns at its edges: broader
    rocking curves than one slab of thickness t)."""
    s = -(Gb[..., 2] + 1e-3 * (tau_mrad[0] * Gb[..., 0] + tau_mrad[1] * Gb[..., 1]) + 0.5 * LAM_NM * g ** 2)
    gam = np.sqrt(s * s + q * q)
    out = 0.0
    for tt in np.linspace(max(0.5, t / n_t), t, n_t):
        out = out + np.sin(np.pi * tt * gam) ** 2
    return q * q * out / n_t / (gam * gam)


# ------------------------------------------------------------------------------------------------ pattern
def central_beam(p):
    s = ndi.gaussian_filter(p, 2)
    y0, x0 = np.unravel_index(np.argmax(s), s.shape); w = 12
    sub = p[max(0, y0 - w):y0 + w + 1, max(0, x0 - w):x0 + w + 1].astype(float)
    sub = np.clip(sub - 0.5 * sub.max(), 0, None); yy, xx = np.indices(sub.shape)
    return np.array([max(0, y0 - w) + (yy * sub).sum() / sub.sum(), max(0, x0 - w) + (xx * sub).sum() / sub.sum()])


def prepare(p, r_in=12, mask_px=110):
    """Top-hat image, spot-sum map (integrated intensity in a disc of r_in around each pixel, local background
    removed), transmitted beam T, detected spots (rows, cols, I)."""
    p = np.asarray(p, float)
    T = central_beam(p)
    yy, xx = np.indices(p.shape)
    rT = np.hypot(yy - T[0], xx - T[1])
    sm = ndi.gaussian_filter(p, 2)
    ri = rT.astype(int)                                       # rings around T (disc edge, halo): azimuthal median
    med = np.zeros(ri.max() + 1)
    order = np.argsort(ri.ravel()); rs = ri.ravel()[order]; vs = sm.ravel()[order]
    cuts = np.searchsorted(rs, np.arange(ri.max() + 2))
    for k in range(ri.max() + 1):
        if cuts[k + 1] > cuts[k]:
            med[k] = np.median(vs[cuts[k]:cuts[k + 1]])
    th = np.clip(sm - med[ri], 0, None)
    th = ndi.white_tophat(th, size=61)
    th[rT < mask_px] = 0
    k = (np.hypot(*np.indices((2 * r_in + 1,) * 2) - r_in) <= r_in).astype(float)
    S = ndi.convolve(th, k, mode="constant")
    noise = 1.4826 * np.median(np.abs(th[rT >= mask_px] - np.median(th[rT >= mask_px]))) + 1e-9
    disc = float(p[rT < 40].sum())                            # transmitted beam: absolute scale of the spots
    thr = max(8 * noise * k.sum() ** 0.5, 0.02 * S.max(), 3e-5 * disc)
    pk = (ndi.maximum_filter(S, 2 * r_in + 1) == S) & (S > thr)
    rr, cc = np.nonzero(pk)
    spots = np.column_stack([rr, cc, S[rr, cc]]) if len(rr) else np.zeros((0, 3))
    spots = spots[np.argsort(-spots[:, 2])][:80]
    crystal = 1 <= len(spots) <= 40 and spots[0, 2] > 4e-4 * disc   # amorphous / empty: none, or speckle everywhere
    if not crystal:
        spots = np.zeros((0, 3))
    return dict(th=th, S=S, T=T, spots=spots, shape=p.shape, mask_px=mask_px, noise=noise, disc=disc)


def lattice_origin(preps, tol=6.0):
    """C - T (rows, cols) from Friedel pairs: midpoints of spot pairs (all patterns of one crystal, tau fixed in a
    run) vote; the densest cluster wins. Returns (offset, number of pairs) or (None, 0)."""
    mids, w = [], []
    for P in preps:
        s = P["spots"]
        for i in range(len(s)):
            for j in range(i + 1, len(s)):
                mids.append((s[i, :2] + s[j, :2]) / 2 - P["T"]); w.append(math.sqrt(s[i, 2] * s[j, 2]))
    if len(mids) < 2:
        return None, 0
    mids = np.array(mids); w = np.array(w); w = w / w.max()
    D = np.hypot(*(mids[:, None, :] - mids[None, :, :]).transpose(2, 0, 1))
    near = D < tol
    sc = (near * np.sqrt(w)[None, :]).sum(1)
    i = int(np.argmax(sc)); sel = near[i]
    if sel.sum() < 2:
        return None, 0
    return (mids[sel] * w[sel, None]).sum(0) / w[sel].sum(), int(sel.sum())


# ------------------------------------------------------------------------------------------------ geometry
def rot_from_vec(r):
    """Rotation matrix from a rotation vector (rad)."""
    th = float(np.linalg.norm(r))
    if th < 1e-12:
        return np.eye(3)
    k = np.asarray(r) / th; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K


def frame_from_dir(d, psi):
    """Rotation crystal -> beam with crystal direction d along the beam (z) and in-plane angle psi."""
    d = d / np.linalg.norm(d)
    a = np.array([1.0, 0, 0]) if abs(d[0]) < 0.9 else np.array([0, 1.0, 0])
    e1 = np.cross(a, d); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1)
    R0 = np.vstack([e1, e2, d])                               # crystal -> (e1, e2, d)
    c, s = math.cos(psi), math.sin(psi)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ R0


def sphere_grid(step_deg):
    """Nearly uniform unit vectors (Fibonacci) with ~step_deg spacing, full sphere."""
    n = int(4 * math.pi / math.radians(step_deg) ** 2)
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n); th = math.pi * (1 + 5 ** 0.5) * i
    return np.column_stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)])


def predict_px(R, M, C, pxi, t, tau, shape, mask=None):
    """Predicted spot positions (rows, cols) and intensities for orientation R, inside the frame."""
    Gb = M["G"] @ R.T
    I = intensities(Gb, M["g"], M["q"], t, tau)
    rows = C[0] - Gb[:, 1] / pxi; cols = C[1] + Gb[:, 0] / pxi
    ok = (rows > 15) & (rows < shape[0] - 15) & (cols > 15) & (cols < shape[1] - 15)
    if mask is not None:
        ok &= np.hypot(rows - mask[0], cols - mask[1]) >= mask[2]
    return rows[ok], cols[ok], I[ok]


def merge_spots(r, c, I, rad=8.0):
    """Sum the intensities of predicted spots closer than rad px (position of the strongest)."""
    from scipy.spatial import cKDTree
    pairs = cKDTree(np.column_stack([r, c])).query_pairs(rad, output_type="ndarray")
    if len(pairs) == 0:
        return r, c, I
    lab = np.arange(len(r))
    def root(i):
        while lab[i] != i:
            lab[i] = lab[lab[i]]; i = lab[i]
        return i
    for a, b in pairs:
        ra, rb = root(a), root(b)
        if ra != rb:
            lab[max(ra, rb)] = min(ra, rb)
    roots = np.array([root(i) for i in range(len(r))])
    u, inv = np.unique(roots, return_inverse=True)
    Is = np.zeros(len(u)); np.add.at(Is, inv, I)
    rep = np.zeros(len(u), int); best = np.full(len(u), -1.0)
    for i, k in enumerate(inv):
        if I[i] > best[k]:
            best[k] = I[i]; rep[k] = i
    return r[rep], c[rep], Is


def score_R(R, P, M, C, pxi, t, tau):
    """Cosine between sqrt predicted and sqrt measured spot sums at the predicted positions."""
    r, c, I = predict_px(R, M, C, pxi, t, tau, P["shape"], mask=(P["T"][0], P["T"][1], P["mask_px"] + 12))
    if len(I) == 0 or I.max() <= 0:
        return 0.0
    r, c, I = merge_spots(r, c, I)                          # reflections projected onto one spot (HOLZ over ZOLZ)
    m = ndi.map_coordinates(P["S"], [r, c], order=1)
    m = np.sqrt(np.clip(m, 0, None)); w = np.sqrt(I)
    return float(w @ m / (np.linalg.norm(w) * np.linalg.norm(m) + 1e-12))


# ------------------------------------------------------------------------------------------------ search
def zone_tilt(R, M, zone=None):
    """(uvw, y) for the zone nearest to the beam (or the given one): y = scored tilt (mrad, camera x right, y up),
    same sign convention as lib_tem.est_mgo001 (dy = J_TILT0 @ d(alpha, beta))."""
    best = None
    for uvw, d in M["zones"]:
        if zone is not None and tuple(uvw) != tuple(zone):
            continue
        db = R @ d
        if db[2] < 0:
            db = -db
        ang = math.atan2(math.hypot(db[0], db[1]), db[2])
        if best is None or ang < best[0]:
            best = (ang, uvw, -1e3 * np.array([db[0] / db[2], db[1] / db[2]]))
    return best[1], best[2]


def polar_image(P, C, pxi, r_max=11.0, dr=0.04, nphi=720, sig=0.07):
    """Measured spots (relative to C, camera x right / y up, 1/nm) rendered into a polar image (r, phi), sqrt(I)."""
    s = P["spots"]
    nr = int(r_max / dr) + 1
    img = np.zeros((nr, nphi))
    if len(s) == 0:
        return img, dr
    gx = (s[:, 1] - C[1]) * pxi; gy = -(s[:, 0] - C[0]) * pxi
    rr = np.arange(nr) * dr; ph = np.arange(nphi) * 2 * math.pi / nphi
    w = np.sqrt(s[:, 2]); w /= w.max()
    for x, y, a in zip(gx, gy, w):
        r0 = math.hypot(x, y); p0 = math.atan2(y, x)
        if r0 < 0.5 or r0 > r_max:
            continue
        dphi = np.angle(np.exp(1j * (ph - p0)))
        img += a * np.exp(-0.5 * ((rr[:, None] - r0) / sig) ** 2 - 0.5 * (r0 * dphi[None, :] / sig) ** 2)
    return img, dr


def coarse(P, M, C, pxi, t=10.0, step_deg=1.5, nphi=720, keep=30, r_det=None):
    """Grid over beam directions (crystal frame) x in-plane angle. Returns [(score, R)] best first."""
    img, dr = polar_image(P, C, pxi, nphi=nphi)
    nr = img.shape[0]
    if r_det is None:
        h, w_ = P["shape"]; r_det = min(C[0], h - C[0], C[1], w_ - C[1]) * pxi
    r_min = (P["mask_px"] + 12) * pxi
    out = []
    G, g, q = M["G"], M["g"], M["q"]
    psis = np.arange(nphi) * 2 * math.pi / nphi
    for d in sphere_grid(step_deg):
        R0 = frame_from_dir(d, 0.0)
        Gb = G @ R0.T
        I = intensities(Gb, g, q, t)
        r = np.hypot(Gb[:, 0], Gb[:, 1])
        ok = (I > 0.1 * I.max()) & (r < r_det) & (r > r_min * 0.6)
        if ok.sum() < 2:
            continue
        ri = np.clip(np.round(r[ok] / dr).astype(int), 0, nr - 1)
        pi0 = np.round(np.arctan2(Gb[ok, 1], Gb[ok, 0]) / (2 * math.pi) * nphi).astype(int)
        w = np.sqrt(I[ok]); w = w / np.linalg.norm(w)
        idx = (pi0[:, None] + np.arange(nphi)[None, :]) % nphi
        sc = (w[:, None] * img[ri[:, None], idx]).sum(0)
        j = int(np.argmax(sc))
        out.append((float(sc[j]), d, psis[j]))
    out.sort(key=lambda o: -o[0])
    return [(s, frame_from_dir(d, psi)) for s, d, psi in out[:keep]]


def refine(R0, P, M, C, pxi, tau, ts=(4.0, 7.0, 10.0, 15.0, 22.0)):
    best = None
    for t in ts:
        f = lambda r: -score_R(rot_from_vec(r) @ R0, P, M, C, pxi, t, tau)
        res = minimize(f, np.zeros(3), method="Nelder-Mead",
                       options=dict(initial_simplex=np.vstack([np.zeros(3), np.eye(3) * 0.01]), xatol=2e-4, fatol=1e-4, maxiter=300))
        if best is None or res.fun < best[0]:
            best = (res.fun, rot_from_vec(res.x) @ R0, t)
    return -best[0], best[1], best[2]


def estimate(pat, pxi, mpp, mat, off=None, n_refine=8, R_prior=None, log=None):
    """Orientation from one pattern. off = C - T (rows, cols) if known from earlier patterns (else Friedel on this
    one). R_prior: orientation from the previous pattern rotated by the stage step (skips the coarse search when it
    still fits). Returns dict(R, score, t, C, tau, uvw, e)."""
    M = material(mat)
    P = prepare(pat)
    if off is None:
        off, _ = lattice_origin([P])
        if off is None:
            off = np.zeros(2)
    C = P["T"] + off
    tau = (off[1] * mpp, -off[0] * mpp)
    cands = []
    if R_prior is not None:
        cands.append(refine(R_prior, P, M, C, pxi, tau))
    if not cands or cands[0][0] < 0.8:
        cs = coarse(P, M, C, pxi)
        seen = []
        for s, R in cs:
            if len(seen) >= n_refine:
                break
            if any(np.arccos(np.clip((np.trace(R @ S.T) - 1) / 2, -1, 1)) < math.radians(3) for S in seen):
                continue
            seen.append(R); cands.append(refine(R, P, M, C, pxi, tau))
    sc, R, t = max(cands, key=lambda c: c[0])
    uvw, e = zone_tilt(R, M)
    return dict(R=R, score=sc, t=t, C=C, tau=np.array(tau), off=off, uvw=uvw, e=e, n_spots=len(P["spots"]))


# ------------------------------------------------------------------------------------------------ several tilts
def stage_rot(alpha_deg, beta_deg):
    """Specimen -> beam frame for stage tilts alpha (about x), beta (about y) (double-tilt holder; matches J_TILT0)."""
    a, b = math.radians(alpha_deg), math.radians(beta_deg)
    Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    return Ry @ Rx


def _misang(R, S):
    return math.acos(max(-1.0, min(1.0, (np.trace(R @ S.T) - 1) / 2)))


def estimate_joint(obs, pxi, mpp, mat, off=None, Rs_prior=None, n_refine=10, log=None):
    """Orientation of one crystal from several patterns at known stage tilts.
    obs: list of (pattern, alpha_deg, beta_deg) or of (prepared dict, alpha, beta). Returns dict(Rs = crystal ->
    specimen, score, t, off, tau, per-pattern scores, P = prepared patterns)."""
    M = material(mat)
    P = [(o[0] if isinstance(o[0], dict) else prepare(o[0])) for o in obs]
    S = [stage_rot(o[1], o[2]) for o in obs]
    if off is None:
        off, _ = lattice_origin(P)
        if off is None:
            off = np.zeros(2)
    tau = (off[1] * mpp, -off[0] * mpp)
    Cs = [p["T"] + off for p in P]
    w = np.array([max(1, min(len(p["spots"]), 12)) for p in P], float); w /= w.sum()

    def jscore(Rs, t):
        return float(sum(wk * score_R(Sk @ Rs, pk, M, Ck, pxi, t, tau) for wk, Sk, pk, Ck in zip(w, S, P, Cs)))

    cands = []
    ts = (4.0, 7.0, 10.0, 15.0, 22.0)
    if Rs_prior is not None:                               # refine the prior first; coarse search only if it fails
        bp = None
        for t in (7.0, 15.0, 22.0):
            f = lambda r: -jscore(rot_from_vec(r) @ Rs_prior, t)
            res = minimize(f, np.zeros(3), method="Nelder-Mead",
                           options=dict(initial_simplex=np.vstack([np.zeros(3), np.eye(3) * 0.01]), xatol=2e-4, fatol=1e-4, maxiter=400))
            if bp is None or -res.fun > bp[0]:
                bp = (-res.fun, rot_from_vec(res.x) @ Rs_prior, t)
        if bp[0] >= 0.85:
            sc, Rs, t = bp
            per = [score_R(Sk @ Rs, pk, M, Ck, pxi, t, tau) for Sk, pk, Ck in zip(S, P, Cs)]
            return dict(Rs=Rs, score=sc, t=t, off=off, tau=np.array(tau), per=per, P=P)
        cands.append(bp[1])
    order = np.argsort(-np.array([len(p["spots"]) for p in P]))
    for k in order[:4]:                                    # coarse search on the richest patterns
        for sc, Rb in coarse(P[k], M, Cs[k], pxi, keep=40)[:15]:
            cands.append(S[k].T @ Rb)
    if not cands:
        return dict(Rs=np.eye(3), score=0.0, t=7.0, off=off, tau=np.array(tau), per=[0.0] * len(P), P=P)
    ranked = sorted(((max(jscore(R, t) for t in (7.0, 15.0)), R) for R in cands), key=lambda c: -c[0])
    seen, best = [], None
    for s0, R0 in ranked:
        if len(seen) >= n_refine:
            break
        if any(_misang(R0, Q) < math.radians(3) for Q in seen):
            continue
        seen.append(R0)
        for t in ts:
            f = lambda r: -jscore(rot_from_vec(r) @ R0, t)
            res = minimize(f, np.zeros(3), method="Nelder-Mead",
                           options=dict(initial_simplex=np.vstack([np.zeros(3), np.eye(3) * 0.01]), xatol=2e-4, fatol=1e-4, maxiter=400))
            if best is None or -res.fun > best[0]:
                best = (-res.fun, rot_from_vec(res.x) @ R0, t)
    sc, Rs, t = best
    per = [score_R(Sk @ Rs, pk, M, Ck, pxi, t, tau) for Sk, pk, Ck in zip(S, P, Cs)]
    return dict(Rs=Rs, score=sc, t=t, off=off, tau=np.array(tau), per=per, P=P)
