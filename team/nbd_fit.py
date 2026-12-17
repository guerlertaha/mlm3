"""NBD tilt estimator for a cubic crystal near a known zone axis (no twin truth; moves into lib_tem when it works).

Model (two-beam per reflection, as for a thin particle): a reflection g of the zero-order Laue zone has the excitation
error s_g = -(v . g + lam g^2 / 2), where v (rad, 2-vector in the camera frame) is the tilt of the zone axis away from
the beam. Intensity I_g = |q_g|^2 sin^2(pi gamma t) / |gamma|^2, gamma = sqrt(s^2 + q_g^2), q_g = 1/xi_g. Measured:
integrated spot intensities at the lattice points (found in the pattern) relative to the central beam. Fit v (and the
thickness t, a scale) by a grid search plus refinement. Then v -> stage tilt through a Jacobian from test tilts.

Offline check:  python nbd_fit.py data/nbd_probe_11.npz"""
import math, sys
import numpy as np
from scipy import ndimage as ndi

LAM_NM = 1.9687e-3                                  # 300 kV
# zone [001] of rock salt: ZOLZ reflections (h, k, 0), h, k even. Extinction distances (nm, 300 kV) from the structure
# factors of MgO (a = 0.4212 nm): 200 66, 220 98, 400 155, 420 183.
CRYSTALS = {"MgO": dict(a_nm=0.42117, xi={(2, 0): 66.2, (2, 2): 97.6, (4, 0): 154.7, (4, 2): 182.7})}


def zolz(cryst="MgO", g_max=11.0):
    """Reciprocal vectors (1/nm, crystal frame, 2-D) of the [001] ZOLZ with their q = 1/xi (complex, absorption)."""
    c = CRYSTALS[cryst]; a = c["a_nm"]; out = []
    for h in range(-6, 7, 2):
        for k in range(-6, 7, 2):
            key = tuple(sorted((abs(h), abs(k)), reverse=True))
            if (h, k) == (0, 0) or key not in c["xi"]:
                continue
            g = np.array([h, k], float) / a
            if np.linalg.norm(g) <= g_max:
                out.append((g, (1 / c["xi"][key]) * (1 + 0.08j)))
    G = np.array([o[0] for o in out]); Q = np.array([o[1] for o in out])
    return G, Q


def central_beam(p):
    s = ndi.gaussian_filter(p, 2)
    r0 = np.array(np.unravel_index(np.argmax(s), s.shape), float)
    y0, x0 = int(r0[0]), int(r0[1]); w = 12
    sub = p[max(0, y0 - w):y0 + w + 1, max(0, x0 - w):x0 + w + 1].astype(float)
    sub = np.clip(sub - 0.5 * sub.max(), 0, None); yy, xx = np.indices(sub.shape)
    return np.array([max(0, y0 - w) + (yy * sub).sum() / sub.sum(), max(0, x0 - w) + (xx * sub).sum() / sub.sum()])


def spot_sums(p, c, pts, r_in, r_out):
    """Integrated intensity in a disc of r_in around each point (rows, cols), minus the median of the annulus to r_out."""
    out = []
    n = p.shape[0]
    for y, x in pts:
        y0, x0 = int(round(y)), int(round(x))
        if not (r_out <= y0 < n - r_out and r_out <= x0 < n - r_out):
            out.append(np.nan); continue
        sub = p[y0 - r_out:y0 + r_out + 1, x0 - r_out:x0 + r_out + 1]
        yy, xx = np.indices(sub.shape); d = np.hypot(yy - (y - y0) - r_out, xx - (x - x0) - r_out)
        bg = np.median(sub[(d > r_in + 1) & (d <= r_out)])
        out.append(float((sub[d <= r_in] - bg).sum()))
    return np.array(out)


def _tophat(p):
    return ndi.white_tophat(ndi.gaussian_filter(p.astype(float), 3), size=61)


def lattice_score(th, T, off, psi, G, k):
    P = positions(T + off, psi, G, k)
    P = P[(P.min(1) > 5) & (P.max(1) < th.shape[0] - 6)]
    if len(P) < 4:
        return -1.0
    return float(ndi.map_coordinates(th, P.T, order=1).sum())


def lattice(pats, px_invnm, cryst="MgO", off_px=110, off_step=3, psi_step=0.5):
    """Lattice origin and in-plane angle, common to a set of patterns of one crystal in one run.
    In the twin the diffracted spots sit at the transmitted beam T plus the beam tilt (tau / mrad per px), the
    transmitted disc itself does not move with tau: the origin C = T + off is searched within +-off_px of T.
    Returns off (rows, cols), psi, list of T. Coarse grid on the summed top-hat response, then a finer one."""
    G, _ = zolz(cryst)
    k = 1.0 / px_invnm
    Ts = [central_beam(p) for p in pats]
    ths = [ndi.maximum_filter(_tophat(p), 9) for p in pats]
    def total(off, psi):
        return sum(lattice_score(th, T, off, psi, G, k) for th, T in zip(ths, Ts))
    best = (-1, None, None)
    for psi in np.radians(np.arange(0, 90, 2.0)):
        for dy in np.arange(-off_px, off_px + 1, 3 * off_step):
            for dx in np.arange(-off_px, off_px + 1, 3 * off_step):
                v = total(np.array([dy, dx], float), psi)
                if v > best[0]:
                    best = (v, np.array([dy, dx], float), psi)
    _, off, psi = best
    for _ in range(2):
        cand = [(total(off + np.array([dy, dx]), psi + math.radians(dp)), off + np.array([dy, dx]), psi + math.radians(dp))
                for dp in np.arange(-2, 2.01, psi_step) for dy in np.arange(-6, 7, off_step) for dx in np.arange(-6, 7, off_step)]
        _, off, psi = max(cand, key=lambda c: c[0])
    return off, psi % (math.pi / 2), Ts


def positions(c, psi, G, k):
    cs, sn = math.cos(psi), math.sin(psi)
    return c + k * np.column_stack([-(sn * G[:, 0] + cs * G[:, 1]), cs * G[:, 0] - sn * G[:, 1]])


def camera_vectors(G, psi):
    """g in the camera frame (x right, y up), 1/nm, consistent with positions()."""
    cs, sn = math.cos(psi), math.sin(psi)
    return np.column_stack([cs * G[:, 0] - sn * G[:, 1], sn * G[:, 0] + cs * G[:, 1]])


def model(V, Gc, Q, t):
    """Intensities (len(V), len(G)) for tilt vectors V (rad, (n, 2)) and thickness t (nm)."""
    g2 = (Gc ** 2).sum(1)
    s = -(V @ Gc.T + 0.5 * LAM_NM * g2[None, :])
    gam = np.sqrt(s * s + Q[None, :] ** 2)
    return np.abs(Q[None, :]) ** 2 * np.abs(np.sin(np.pi * gam * t)) ** 2 / np.abs(gam) ** 2


TS = None    # override of the thickness grid (nm); lacey: set from the measured cube size (koord, lib_tem.align_zone_axis)


def fit_tilt(I, Gc, Q, span_mrad=90.0, step_mrad=1.5, ts=np.arange(6, 34, 3.0)):
    """Least squares on sqrt intensities, scale free (analytic). Returns v (rad, camera x right / y up), t, residual,
    and the 2nd-best minimum at least 8 mrad away (ambiguity check)."""
    if TS is not None:
        ts = TS
    ok = np.isfinite(I)
    y = np.sqrt(np.clip(I[ok], 0, None)); Gc, Q = Gc[ok], Q[ok]
    ax = np.arange(-span_mrad, span_mrad + 1e-9, step_mrad) * 1e-3
    VX, VY = np.meshgrid(ax, ax); V = np.column_stack([VX.ravel(), VY.ravel()])
    best = None; res_map = np.full(len(V), np.inf); t_map = np.zeros(len(V))
    for t in ts:
        M = np.sqrt(model(V, Gc, Q, t))
        sc = (M @ y) / np.maximum((M * M).sum(1), 1e-30)
        r = ((M * sc[:, None] - y[None, :]) ** 2).sum(1) / max((y * y).sum(), 1e-30)
        upd = r < res_map; res_map[upd] = r[upd]; t_map[upd] = t
    i = int(np.argmin(res_map)); v = V[i]
    far = np.hypot(*(V - v).T) > 8e-3
    j = int(np.argmin(np.where(far, res_map, np.inf)))
    return dict(v=v, t=float(t_map[i]), res=float(res_map[i]), v2=V[j], res2=float(res_map[j]))


def analyse(p, px_invnm, off, psi, cryst="MgO", r_in=14):
    G, Q = zolz(cryst)
    T = central_beam(p); C = T + off
    P = positions(C, psi, G, 1.0 / px_invnm)
    I = spot_sums(p, C, P, r_in, r_in + 8)
    Gc = camera_vectors(G, psi)
    f = fit_tilt(I / max(np.nanmax(I), 1e-9), Gc, Q)
    f.update(C=C, T=T, psi=psi, I=I, P=P)
    return f


if __name__ == "__main__":
    z = np.load(sys.argv[1] if len(sys.argv) > 1 else "data/nbd_probe_11.npz")
    keys = sorted(k[4:] for k in z.files if k.startswith("pat_"))
    pats = [z["pat_" + k].astype(float) for k in keys]; pxi = float(z["px_" + keys[0]]) * 1e-9
    off, psi, Ts = lattice(pats, pxi)
    mpp = pxi * LAM_NM * 1e3
    print("origin offset (rows, cols) %s px -> beam tilt (x, y) (%+.2f, %+.2f) mrad; psi %.2f deg; truth tau %s" % (
        off.round(1), off[1] * mpp, -off[0] * mpp, math.degrees(psi), np.round(z["tau"], 2)))
    rows = []
    for k, p in zip(keys, pats):
        f = analyse(p, pxi, off, psi)
        ab = z["ab_" + k]; d = ab - np.array([float(z["a0"]), float(z["b0"])])
        rows.append((d[0], d[1], f["v"][0] * 1e3, f["v"][1] * 1e3, float(z["mis_" + k])))
        print("%s dab (%+.2f, %+.2f) deg  true %5.1f mrad | fit v (%+6.1f, %+6.1f) |v| %5.1f t %4.1f res %.3f  alt (%+.0f, %+.0f) res %.3f  psi %.1f" % (
            k, d[0], d[1], rows[-1][4], rows[-1][2], rows[-1][3], math.hypot(rows[-1][2], rows[-1][3]), f["t"], f["res"],
            f["v2"][0] * 1e3, f["v2"][1] * 1e3, f["res2"], math.degrees(f["psi"])))
    X = np.array([[r[0], r[1], 1] for r in rows]) * np.array([17.453, 17.453, 1]); Y = np.array([[r[2], r[3]] for r in rows])
    coef, *_ = np.linalg.lstsq(X, Y, rcond=None); pred = X @ coef
    print("linear v = J (da, db) [mrad/mrad] + v0:\n", coef.round(3))
    print("R2:", (1 - ((Y - pred) ** 2).sum(0) / ((Y - Y.mean(0)) ** 2).sum(0)).round(3),
          " rms resid (mrad):", np.sqrt(((Y - pred) ** 2).mean(0)).round(2))
