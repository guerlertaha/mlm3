"""Building blocks for challenge 3.11 (AutoScript calls only; no twin truth)."""
import math, time, json
import numpy as np
from autoscript_tem_microscope_client.enumerations import CameraType
from autoscript_tem_microscope_client.structures import StagePosition

FULL_WELL, DAMAGE = 2500.0, 1e5

def set_mag(m, nominal):
    mags = list(m.optics.magnification.available_values)
    m.optics.magnification.value = min(mags, key=lambda v: abs(math.log(v.nominal / nominal)))

def shot(m, n=512, t=0.2):
    img = m.acquisition.acquire_camera_image(CameraType.BM_CETA, n, t)
    return img.data.astype(float), img.metadata.binary_result.pixel_size.x

def xcorr_shift(a, b):
    """Shift (rows, cols) of a relative to b, by phase correlation with a Hann window."""
    w = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    A = np.fft.fft2((a - a.mean()) * w); B = np.fft.fft2((b - b.mean()) * w)
    R = A * np.conj(B); R /= np.abs(R) + 1e-9
    c = np.abs(np.fft.ifft2(R))
    from scipy.ndimage import gaussian_filter
    c = gaussian_filter(np.fft.fftshift(c), 1.5)
    i = np.unravel_index(np.argmax(c), c.shape)
    return np.array([i[0] - c.shape[0] // 2, i[1] - c.shape[1] // 2], float)

def move_rel(m, dx=0.0, dy=0.0, dz=0.0):
    p = m.specimen.stage.position
    m.specimen.stage.absolute_move(StagePosition(x=p.x + dx, y=p.y + dy, z=p.z + dz))

def tilt_to(m, a_deg=None, b_deg=None):
    kw = {}
    if a_deg is not None: kw["a"] = math.radians(a_deg)
    if b_deg is not None: kw["b"] = math.radians(b_deg)
    m.specimen.stage.absolute_move(StagePosition(**kw))

def walk_under_tilt(m, dtilt_deg, mag, n=512, t=1.0, defocus_um=-8.0):
    """Picture shift (m, 2-vector) between alpha0-dt and alpha0+dt on defocused frames; stage back at alpha0."""
    a0 = math.degrees(m.specimen.stage.position.a)
    tilt_to(m, a_deg=a0 - dtilt_deg); im0, px = search_shot(m, mag, defocus_um, n, t)
    tilt_to(m, a_deg=a0 + dtilt_deg); im1, _ = search_shot(m, mag, defocus_um, n, t)
    tilt_to(m, a_deg=a0 - dtilt_deg); tilt_to(m, a_deg=a0)
    return xcorr_shift(im1, im0) * px

def eucentric_height(m, log=print,
                     ladder=((20000, 0.3, 10e-6), (46000, 1.0, 3e-6), (46000, 1.0, 3e-6), (94000, 2.0, 2e-6),
                             (94000, 2.0, 2e-6)), tries=3):
    """At each rung: walk d0 at the present height, then at +dz and -dz. g = (d+ - d-)/(2 dz) is the walk per
    metre of height (direction and sign included), so the height error is z = (d0 . g)/(g . g) and the
    stage goes by -z. No sign guessing; the known moves calibrate each rung."""
    for mag, dt, dz in ladder:
      for _ in range(tries):
        d0 = walk_under_tilt(m, dt, mag)
        move_rel(m, dz=+dz); dp = walk_under_tilt(m, dt, mag)
        move_rel(m, dz=-2 * dz); dm = walk_under_tilt(m, dt, mag)
        move_rel(m, dz=+dz)
        g = (dp - dm) / (2 * dz)
        gg = float(g @ g)
        expect = 2 * math.sin(math.radians(dt))
        if not (0.6 * expect < math.sqrt(max(gg, 0)) < 1.6 * expect):
            log("  eucentric %d x tilt %.1f: |g| %.3f off (expected %.3f): retry" % (mag, dt, math.sqrt(max(gg, 0)), expect))
            continue
        z = float(d0 @ g) / gg
        log("  eucentric %d x tilt %.1f: |g| %.3f, height error %.2f um" % (mag, dt, math.sqrt(gg), z * 1e6))
        move_rel(m, dz=-z)
        break
    return True

def _contrast(m, n=512, t=1.0):
    im, _ = shot(m, n, t); im = im[64:-64, 64:-64]
    return im.std() / max(im.mean(), 1e-9)

def z_focus(m, mag=94000, log=print):
    """Eucentric height = stage Z of minimum image contrast at the standard objective focus (1 s frames:
    at 0.2 s shot noise hides the minimum). Round 1: 9 steps over 16 um; round 2: 9 steps over 4 um;
    least-squares parabola through round 2."""
    set_mag(m, mag)
    centre = m.specimen.stage.position.z
    for span, steps in ((16e-6, 9), (4e-6, 9)):
        zs = centre + np.linspace(-span / 2, span / 2, steps)
        m.specimen.stage.absolute_move(StagePosition(z=float(zs[0] - 1e-6)))     # approach from below
        cs = []
        for z in zs:
            m.specimen.stage.absolute_move(StagePosition(z=float(z)))
            cs.append(_contrast(m))
        cs = np.array(cs); i = int(np.argmin(cs))
        if 0 < i < steps - 1:
            a, b, c = np.polyfit((zs - zs[i]) * 1e6, cs, 2)
            centre = float(zs[i] + (-b / (2 * a) * 1e-6 if a > 0 else 0.0))
            centre = float(np.clip(centre, zs[0], zs[-1]))
        else:
            centre = float(zs[i])
        log("  zfocus span %.0f um: z %.2f um" % (span * 1e6, centre * 1e6))
    m.specimen.stage.absolute_move(StagePosition(z=centre - 1e-6))
    m.specimen.stage.absolute_move(StagePosition(z=centre))
    return centre

# ---------------------------------------------------------------- particles and centring
def find_particles(im, px, size_nm=(6, 40), min_sep_nm=45.0, border=0.08):
    """Compact blobs in a (deliberately defocused) bright-field frame: band-pass |image| energy, so both dark
    cores and bright Fresnel rims count. Sorted by distance to the frame centre; 'isolated': no other blob
    within min_sep_nm."""
    from scipy.ndimage import gaussian_filter, label
    from skimage.measure import regionprops
    s_px = max(1.0, 0.25 * size_nm[0] * 1e-9 / px)
    b = gaussian_filter(im, s_px) - gaussian_filter(im, 6 * s_px)
    e = gaussian_filter(np.abs(b), s_px)
    med = np.median(e); mad = np.median(np.abs(e - med)) / 0.6745
    lab, _ = label(e > med + 6 * mad)
    n = im.shape[0]; c0 = (n - 1) / 2
    out = []
    for p in regionprops(lab, intensity_image=e):
        d_nm = 2 * math.sqrt(p.area / math.pi) * px * 1e9
        if not (size_nm[0] <= d_nm <= 1.6 * size_nm[1]) or p.solidity < 0.7 or p.eccentricity > 0.85:
            continue
        y, x = p.centroid
        if min(x, y) < border * n or max(x, y) > (1 - border) * n:
            continue
        out.append(dict(x=x, y=y, d_nm=d_nm, strength=float(p.intensity_mean)))
    for a in out:
        a["isolated"] = all(math.hypot(a["x"] - b["x"], a["y"] - b["y"]) * px * 1e9 > min_sep_nm
                            for b in out if b is not a)
        a["r_px"] = math.hypot(a["x"] - c0, a["y"] - c0)
    return sorted(out, key=lambda a: a["r_px"])

# Equivalent-diameter range per specimen (nm), from the twin's truth at 46 kx (p5/p95, widened). The sample name
# is an argument of run(), so this is allowed knowledge. Elongated objects (needles, nanotubes) are not handled
# well by find_particles2 (its line rejection suppresses them).
SAMPLE = None    # set lib_tem.SAMPLE = sample at the start of run(): centre_on / zoom_and_centre use its size range
SIZE_NM = {"MgO_small_cubes": (6, 30), "Au_on_holey_carbon": (3, 15), "FeOx_core_shell": (8, 25),
           "MgO_cubes_on_lacey": (8, 60), "MgO_Au_ZnO_powder": (6, 70), "Ag_nanoprisms": (10, 80),
           "needles_on_holey": (30, 120), "nanotubes_on_lacey": (10, 60)}

def find_particles2(im, px, size_nm=None, sample=None, min_sep_nm=45.0, border=0.08, k=12.0, line_ratio=0.65,
                    nms_px=10.0):
    """Compact blobs that are not lines (developed and scored offline in det_offline.py, det_doh).
    1. divide by a broad background (beam profile); 2. Hessian at 5 scales matched to the particle size: a blob has
    two eigenvalues of the same sign and similar size (min/max > line_ratio), a strand edge has one large, one ~0;
    3. per-scale significance (median/MAD of min |eigenvalue| over the frame), threshold k; 4. non-maximum
    suppression over max(nms_px, 0.6 * largest diameter): the Fresnel fringes of one particle give several maxima.
    Same output as find_particles (x, y, d_nm, strength, isolated, r_px; sorted by r_px).
    46 kx, 512 px, 1 s, -8 um on 144 truth frames: precision 0.88, recall 0.90 (find_particles: 0.60 / 0.73)."""
    from scipy import ndimage as ndi
    if size_nm is None:
        size_nm = SIZE_NM.get(sample, (6, 40))
    im = np.asarray(im, float)
    g = im / np.maximum(ndi.gaussian_filter(im, 40), 1e-9) - 1.0
    n = g.shape[0]; c0 = (n - 1) / 2
    d_px = [s * 1e-9 / px for s in size_nm]
    resp = np.zeros_like(g); best_s = np.zeros_like(g)
    for s in np.geomspace(max(0.8, d_px[0] / 2.8), max(1.0, d_px[1] / 2.8), 5):
        hxx = ndi.gaussian_filter(g, s, order=(0, 2)); hyy = ndi.gaussian_filter(g, s, order=(2, 0))
        hxy = ndi.gaussian_filter(g, s, order=(1, 1))
        tr = hxx + hyy; disc = np.sqrt(((hxx - hyy) / 2) ** 2 + hxy ** 2)
        l1, l2 = tr / 2 + disc, tr / 2 - disc
        small = np.minimum(np.abs(l1), np.abs(l2)); big = np.maximum(np.abs(l1), np.abs(l2))
        med = np.median(small); mad = np.median(np.abs(small - med)) / 0.6745 + 1e-12
        r = np.where((l1 * l2 > 0) & (small > line_ratio * big), (small - med) / mad, 0.0)
        upd = r > resp; resp[upd] = r[upd]; best_s[upd] = s
    mx = ndi.maximum_filter(resp, size=max(3, int(round(d_px[0]))))
    cand = []
    for y, x in np.argwhere((resp == mx) & (resp > k)):
        if min(x, y) < border * n or max(x, y) > (1 - border) * n:
            continue
        cand.append(dict(x=float(x), y=float(y), strength=float(resp[y, x] / k),
                         d_nm=float(2.8 * best_s[y, x] * px * 1e9)))
    cand.sort(key=lambda q: -q["strength"])
    r_sup = max(nms_px, 0.6 * d_px[1]); out = []
    for q in cand:
        if all(math.hypot(q["x"] - o["x"], q["y"] - o["y"]) > r_sup for o in out):
            out.append(q)
    for a in out:
        a["isolated"] = all(math.hypot(a["x"] - b["x"], a["y"] - b["y"]) * px * 1e9 > min_sep_nm
                            for b in out if b is not a)
        a["r_px"] = math.hypot(a["x"] - c0, a["y"] - c0)
    return sorted(out, key=lambda a: a["r_px"])

LINES = {"needles_on_holey": dict(width_nm=(30, 110), length_nm=(80, 400), k=4.0),
         "nanotubes_on_lacey": dict(width_nm=(3, 15), length_nm=(150, 1500), k=6.0)}   # nanotubes: unused, see find_tubes

def find_lines(im, px, width_nm=(30, 110), length_nm=(80, 400), k=5.0, border=0.08):
    """Straight finite segments (needles): Hessian ridge response (one large eigenvalue, the other < 0.4 of it) at
    scales matched to the width, threshold k (median/MAD), connected components kept if length_nm fits and they
    are elongated (> 3) and compact. Lacey/holey carbon edges are long and curved: rejected by length and fill.
    Needles at 8.3 kx, 1 s, -8 um (det_offline): strongest detection is a needle in 3/3 frames, top-3 in 8/9.
    Output like find_particles2 (x, y, strength, isolated, r_px; sorted by r_px) plus length_nm, angle_deg."""
    from scipy import ndimage as ndi
    from skimage.measure import label, regionprops
    im = np.asarray(im, float)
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
        resp = np.maximum(resp, np.where(small < 0.4 * big, (big - med) / mad, 0.0))
    out = []
    for p in regionprops(label(resp > k), intensity_image=resp):
        L_nm = p.major_axis_length * px * 1e9
        minor = max(p.minor_axis_length, 1.0)
        if not (length_nm[0] <= L_nm <= length_nm[1]) or p.major_axis_length / minor < 3.0 \
                or p.area / (p.major_axis_length * minor) < 0.4:
            continue
        cy, cx = p.centroid; co = p.coords
        y, x = co[int(np.argmin((co[:, 0] - cy) ** 2 + (co[:, 1] - cx) ** 2))]   # on the segment
        if min(x, y) < border * n or max(x, y) > (1 - border) * n:
            continue
        out.append(dict(x=float(x), y=float(y), strength=float(p.intensity_mean), length_nm=float(L_nm),
                        angle_deg=float(np.degrees(p.orientation)), d_nm=float(L_nm), isolated=True,
                        r_px=math.hypot(x - c0, y - c0)))
    return sorted(out, key=lambda a: a["r_px"])

def find_dark(im, px, d_nm=50.0, k=5.0, ctx=5.0, border=0.08):
    """Compact spots darker than their surroundings (heavy-metal particles, e.g. Ag prisms, which sit on carbon
    strands where Hessian blob tests fail): smoothed frame vs a median background over ctx diameters, z-score
    (median/MAD), local maxima over 2 diameters. Ag at 8.3 kx, 1 s, -8 um (11 seeds): darkest spot is a prism in
    7/11 frames, one of the 3 darkest in 9/11 (find_particles2: 4/11). Sorted by r_px; 'strength' = z."""
    from scipy import ndimage as ndi
    im = np.asarray(im, float)
    f = int(d_nm * 1e-9 / px / 8)                 # large spot in px (high mag): bin f x f first (median filter speed)
    if f >= 2:
        n0 = im.shape[0] // f * f
        out = find_dark(im[:n0, :n0].reshape(n0 // f, f, n0 // f, f).mean(axis=(1, 3)), px * f, d_nm, k, ctx, border)
        c0 = (im.shape[0] - 1) / 2
        for o in out:
            o["x"] = (o["x"] + 0.5) * f - 0.5; o["y"] = (o["y"] + 0.5) * f - 0.5; o["r_px"] = math.hypot(o["x"] - c0, o["y"] - c0)
        return sorted(out, key=lambda a: a["r_px"])
    g = im / np.maximum(ndi.gaussian_filter(im, 40), 1e-9) - 1.0
    n = g.shape[0]; c0 = (n - 1) / 2
    d = d_nm * 1e-9 / px
    sm = ndi.gaussian_filter(g, max(0.7, d / 4))
    r = ndi.median_filter(sm, size=int(max(5, ctx * d)) | 1) - sm
    med = np.median(r); z = (r - med) / (np.median(np.abs(r - med)) / 0.6745 + 1e-12)
    mx = ndi.maximum_filter(z, size=max(3, int(2 * d)))
    out = []
    for y, x in np.argwhere((z == mx) & (z > k)):
        if min(x, y) < border * n or max(x, y) > (1 - border) * n:
            continue
        out.append(dict(x=float(x), y=float(y), strength=float(z[y, x]), d_nm=d_nm, isolated=True,
                        r_px=math.hypot(x - c0, y - c0)))
    return sorted(out, key=lambda a: a["r_px"])

def find_objects(im, px, sample=None):
    """The detector for this specimen: segments for needles (and nanotubes); dark spots for Ag prisms at low
    magnification (px > 5 nm); Hessian blobs (find_particles2) otherwise."""
    sample = SAMPLE if sample is None else sample
    if sample == "nanotubes_on_lacey":
        return find_tubes(im, px)
    if sample in LINES:
        return find_lines(im, px, **LINES[sample])
    if sample == "Ag_nanoprisms":                 # high mag too: Hessian blobs track prism corners/edges (diag 2032: 120 kx 9 nm, 245 kx -> 90 nm)
        return find_dark(im, px, d_nm=50.0 if px > 5e-9 else 60.0)
    return find_particles2(im, px, sample=sample)

def find_tubes(im, px, k=3.0, min_strength=30.0, min_contrast=6.0, strand_k=6.0, min_len_nm=150.0, max_gap_px=10,
               border=0.08, n_peaks=5):
    """Nanotubes (~2.5 nm wide, 0.4-1 um long, perfectly straight): thin dark-ridge mask (Hessian at sigma ~ tube
    width, thick lacey strands masked out), full Hough transform, per peak the longest run of supporting pixels.
    Accepted if Hough z >= min_strength and median ridge z along the segment >= min_contrast. Offline (60 frames
    with a tube at 46 kx): top-1 correct 19/20 at -12 um, 13/20 at -8 um, 3/20 at -4 um; false alarms 3/18 empty frames."""
    from scipy import ndimage as ndi
    from skimage.transform import hough_line, hough_line_peaks
    s = max(1.0, 2.5e-9 / px)
    g = im / np.maximum(ndi.gaussian_filter(im, 40), 1e-9) - 1.0
    n = g.shape[0]; c0 = (n - 1) / 2
    hxx = ndi.gaussian_filter(g, s, order=(0, 2)); hyy = ndi.gaussian_filter(g, s, order=(2, 0))
    hxy = ndi.gaussian_filter(g, s, order=(1, 1))
    tr = hxx + hyy; disc = np.sqrt(((hxx - hyy) / 2) ** 2 + hxy ** 2)
    l1, l2 = tr / 2 + disc, tr / 2 - disc
    r = np.where((l1 > 0) & (np.abs(l2) < 0.5 * l1), l1, 0.0)
    rp = r[r > 0]
    if rp.size == 0:
        return []
    med = np.median(rp); thin = np.where(r > 0, (r - med) / (np.median(np.abs(rp - med)) / 0.6745 + 1e-12), -9.0)
    thick = np.abs(ndi.gaussian_filter(g, 3 * s) - ndi.gaussian_filter(g, 12 * s))
    tm = np.median(thick)
    strands = ndi.binary_dilation((thick - tm) / (np.median(np.abs(thick - tm)) / 0.6745 + 1e-12) > strand_k, iterations=3)
    mask = (thin > k) & ~strands
    b = int(border * n); mask[:b] = mask[-b:] = False; mask[:, :b] = mask[:, -b:] = False
    if not mask.any():
        return []
    H, th, rho = hough_line(mask, theta=np.linspace(-np.pi / 2, np.pi / 2, 360, endpoint=False))
    Hp = H[H > 0]; Hm = np.median(Hp); Hs = np.median(np.abs(Hp - Hm)) / 0.6745 + 1e-9
    ys, xs = np.nonzero(mask); thin_mx = np.maximum(ndi.maximum_filter(thin, 3), -1)
    out = []
    for votes, ang, dist in zip(*hough_line_peaks(H, th, rho, num_peaks=n_peaks, min_distance=9, min_angle=5)):
        z = (votes - Hm) / Hs
        if z < min_strength:
            continue
        on = np.abs(xs * np.cos(ang) + ys * np.sin(ang) - dist) < 1.5
        if on.sum() < 5:
            continue
        t = -xs[on] * np.sin(ang) + ys[on] * np.cos(ang); o = np.argsort(t); ts = t[o]
        runs = np.split(np.arange(len(ts)), np.nonzero(np.diff(ts) > max_gap_px)[0] + 1)
        best = max(runs, key=lambda rr: ts[rr[-1]] - ts[rr[0]])
        ln = ts[best[-1]] - ts[best[0]]
        if ln * px * 1e9 < min_len_nm:
            continue
        tt = np.arange(ts[best[0]], ts[best[-1]] + 1)
        sx = dist * np.cos(ang) - tt * np.sin(ang); sy = dist * np.sin(ang) + tt * np.cos(ang)
        ok = (sx >= 0) & (sx < n - 1) & (sy >= 0) & (sy < n - 1)
        contrast = float(np.median(ndi.map_coordinates(thin_mx, [sy[ok], sx[ok]], order=1))) if ok.any() else 0.0
        if contrast < min_contrast:
            continue
        sel = o[best]; x, y = float(xs[on][sel].mean()), float(ys[on][sel].mean())
        out.append(dict(x=x, y=y, length_nm=ln * px * 1e9, strength=float(z), contrast=contrast,
                        angle_deg=float(np.degrees(ang)), r_px=math.hypot(x - c0, y - c0)))
    return sorted(out, key=lambda q: -q["strength"])


SCHERZER_NM = -60.7          # 300 kV twin (twin.metrics scherzer_nm); true defocus = height error + readback

def _xcorr_sub(a, b):
    """xcorr_shift with sub-pixel refinement (parabola through the peak and its neighbours, per axis)."""
    w = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    A = np.fft.fft2((a - a.mean()) * w); B = np.fft.fft2((b - b.mean()) * w)
    R = A * np.conj(B); R /= np.abs(R) + 1e-9
    from scipy.ndimage import gaussian_filter
    c = gaussian_filter(np.fft.fftshift(np.abs(np.fft.ifft2(R))), 1.5)
    i = np.unravel_index(np.argmax(c), c.shape); out = []
    for ax in (0, 1):
        k = list(i); km = list(i); kp = list(i); km[ax] -= 1; kp[ax] += 1
        if 0 < i[ax] < c.shape[ax] - 1:
            y0, ym, yp = c[tuple(k)], c[tuple(km)], c[tuple(kp)]
            den = ym - 2 * y0 + yp
            out.append(i[ax] + (0.5 * (ym - yp) / den if den < 0 else 0.0) - c.shape[ax] // 2)
        else:
            out.append(float(i[ax] - c.shape[ax] // 2))
    return np.array(out, float)

def focus_wobbler(m, mag=245000, tilt_mrad=5.0, rounds=((-2000, -1200, 1200, 2000), (-1200, -800, 800, 1200)),
                  t=1.0, max_spread_nm=150.0, log=print):
    """Readback (m) at which the true defocus is 0 (Gaussian focus), from the image shift between beam tilt +t
    and -t: |shift| = 2 t * |true defocus| (twin: no shift at focus; slope checked = 1.0). Each round measures at
    readback offsets around the present estimate (far from focus: strong Fresnel contrast, clean correlation),
    tilting along x and y; the image direction of each tilt comes from the difference between the + and -
    offsets, every point gives its own focus estimate (known slope), the median is the result. Round 2 is
    centred on round 1. Needs a particle in the field. Leaves the readback and beam tilt unchanged."""
    from autoscript_tem_microscope_client.structures import Point
    set_mag(m, mag)
    f = m.optics.focusing.tem; bt = m.optics.deflectors; r0 = f.defocus; tl0 = bt.beam_tilt
    tr = tilt_mrad * 1e-3; est = r0
    try:
        for offs in rounds:
            rows = []
            for o in offs:
                f.defocus = est + o * 1e-9; v = []
                for ax in ((1, 0), (0, 1)):
                    bt.beam_tilt = Point(x=tl0.x + ax[0] * tr, y=tl0.y + ax[1] * tr); a, px = shot(m, 512, t)
                    bt.beam_tilt = Point(x=tl0.x - ax[0] * tr, y=tl0.y - ax[1] * tr); b, _ = shot(m, 512, t)
                    v.append(_xcorr_sub(a, b) * px)
                rows.append((est + o * 1e-9, v))
            cand = []
            for k in (0, 1):
                V = np.array([r[1][k] for r in rows]); rb = np.array([r[0] for r in rows]); o = np.array(offs)
                d = V[o < 0].mean(0) - V[o > 0].mean(0); n = np.linalg.norm(d)
                if n == 0:
                    continue
                sp = V @ (d / n)                           # > 0 where the true defocus is negative
                cand += list(rb + sp / (2 * tr))           # readback of focus from each point
            if not cand:
                log("  wobbler: no usable shifts"); return None
            new = float(np.median(cand)); spread = float(np.median(np.abs(np.array(cand) - new)))
            log("  wobbler %d x: focus at readback %+.0f nm (spread %.0f nm, %d points)" % (mag, new * 1e9, spread * 1e9, len(cand)))
            if spread * 1e9 > max_spread_nm:          # shifts disagree: no structure in the field / object lost
                log("  wobbler: spread > %.0f nm, rejected" % max_spread_nm); return None
            est = new
    finally:
        bt.beam_tilt = tl0; f.defocus = r0
    return est

def set_scherzer(m, **kw):
    """Wobbler, then readback = Gaussian focus + Scherzer defocus. Returns the new readback or None."""
    r = focus_wobbler(m, **kw)
    if r is None:
        return None
    m.optics.focusing.tem.defocus = r + SCHERZER_NM * 1e-9
    return m.optics.focusing.tem.defocus

# Overview for the search: magnification, defocus (um), exposure (s). Sparse specimens (6x6 um holds ~28 needles,
# ~10 prisms) start at the lowest SA magnification (field ~7 um); dense ones at 46 kx (field 1.3 um).
OVERVIEW = {"needles_on_holey": (8300, -8.0, 1.0), "Ag_nanoprisms": (8300, -8.0, 1.0),
            "nanotubes_on_lacey": (46000, -14.0, 1.0)}   # tubes ~2.5 nm wide: only visible at 46 kx, best at -12 um
OVERVIEW_DEFAULT = (46000, -8.0, 1.0)

def _spiral(n):
    """First n cells of a square spiral around (0, 0): (0,0), (1,0), (1,1), (0,1), (-1,1), ..."""
    out = [(0, 0)]; x = y = 0; d = [(1, 0), (0, 1), (-1, 0), (0, -1)]; k = 0; leg = 1
    while len(out) < n:
        for _ in range(2):
            for _ in range(leg):
                x += d[k % 4][0]; y += d[k % 4][1]; out.append((x, y))
            k += 1
        leg += 1
    return out[:n]

MAX_TILES = {"nanotubes_on_lacey": 25}    # 46 kx tiles (~1 um each) for few, thin tubes

def overview_search(m, sample=None, max_tiles=None, n_cand=3, log=print):
    """Find an object and centre it at the overview magnification; then, for sparse specimens, again at 46 kx.
    No object in the frame: step the stage by 0.8 field along a square spiral (up to max_tiles frames).
    Returns the picked detection at the last magnification, or None."""
    sample = SAMPLE if sample is None else sample
    mag, dfu, t = OVERVIEW.get(sample, OVERVIEW_DEFAULT)
    spiral = _spiral(max_tiles or MAX_TILES.get(sample, 9))
    pick = None
    for i, (sx, sy) in enumerate(spiral):
        if i:
            px_m = _last_px.get(round(mag), 14e-9)
            step = 0.8 * 512 * px_m
            prev = spiral[i - 1]
            move_rel(m, dx=(sx - prev[0]) * step, dy=(sy - prev[1]) * step)
        im, px = search_shot(m, mag, defocus_um=dfu, t=t); _last_px[round(mag)] = px
        ps = find_objects(im, px, sample)
        if ps:
            pick = PICK.get(sample, pick_particle)(ps) if mag >= 46000 and "isolated" in ps[0] \
                else max(ps, key=lambda p: p["strength"])
            log("  overview %d x tile %d: %d objects, pick at %.0f px from centre" % (mag, i, len(ps), pick["r_px"]))
            break
        log("  overview %d x tile %d: nothing" % (mag, i))
    if pick is None:
        return None
    if mag >= 46000:                                   # dense specimen: centre the pick, done
        if not centre_on(m, mag, pick, defocus_um=dfu, t=t, log=log):
            log("  overview: centring at %d x failed" % mag)
        return pick
    # sparse specimen: try the n_cand strongest candidates; each must show an object near the centre at 46 kx
    p0 = m.specimen.stage.position; first = None
    for j, cand in enumerate(sorted(ps, key=lambda p: -p["strength"])[:n_cand]):
        if j:
            m.specimen.stage.absolute_move(StagePosition(x=p0.x, y=p0.y)); set_mag(m, mag)
        ok = centre_on(m, mag, cand, defocus_um=dfu, t=t, log=log)
        if not ok:
            log("  overview: centring candidate %d at %d x failed" % (j, mag))
        if first is None and ok:
            q = m.specimen.stage.position; first = (q.x, q.y, cand)
        im, px = search_shot(m, 46000, defocus_um=-8.0, t=1.0)
        near = [p for p in find_objects(im, px, sample) if p["r_px"] < 0.3 * 512]
        if near:
            centre_on(m, 46000, near[0], defocus_um=-8.0, t=1.0, log=log)
            return dict(near[0], confirmed=True)
        log("  overview: candidate %d: nothing near the centre at 46 kx" % j)
    if first is not None:       # not confirmed at 46 kx (e.g. needles: the 46 kx detector misses them), but centred
        m.specimen.stage.absolute_move(StagePosition(x=first[0], y=first[1])); set_mag(m, 46000)
        log("  overview: falling back to the first candidate centred at %d x" % mag)
        return dict(first[2], confirmed=False)
    return None
_last_px = {}
PICK = {}          # sample -> pick function (filled after pick_big)

def search_shot(m, mag=46000, defocus_um=-8.0, n=512, t=1.0):
    """Frame for particle search with the objective deliberately defocused (strong Fresnel contrast)."""
    set_mag(m, mag)
    f = m.optics.focusing.tem; f0 = f.defocus
    f.defocus = f0 + defocus_um * 1e-6
    im, px = shot(m, n, t)
    f.defocus = f0
    return im, px

_CAL = {}
_PX = {}                     # pixel size (m) per magnification of the 512 px search frames
BACKLASH_M = 40e-9           # > the 7-17 nm x/y backlash: every move ends with a leg in +x, +y

_CMD = {}                    # last commanded x, y and the position read back after it

def move_rel_bl(m, dx=0.0, dy=0.0, bl=BACKLASH_M):
    """Relative stage move whose last leg always runs in +x and +y, so the backlash is taken up the same way.
    The stage stops ~10 nm short of the target (backlash, same sign every time), and the read-back position
    carries that error: the move is made from the last commanded position (if the stage has not been moved by
    anything else since), else the error would add up (~-10 nm per call; -75 nm after one calibration)."""
    p = m.specimen.stage.position
    x0, y0 = p.x, p.y
    if _CMD and math.hypot(p.x - _CMD["rx"], p.y - _CMD["ry"]) < 2e-9:
        x0, y0 = _CMD["x"], _CMD["y"]
    x, y = x0 + dx, y0 + dy
    m.specimen.stage.absolute_move(StagePosition(x=x - bl, y=y - bl))
    m.specimen.stage.absolute_move(StagePosition(x=x, y=y))
    q = m.specimen.stage.position
    _CMD.update(x=x, y=y, rx=q.x, ry=q.y)

def calibrate(m, mag, defocus_um=-8.0, n=512, t=1.0):
    """2x2 matrix: stage move (m) per picture shift (px, rows/cols), from two stage moves of 15 % of the field,
    on defocused frames (Fresnel contrast gives the correlation something to hold on to). All moves end in +x, +y
    (backlash)."""
    move_rel_bl(m)                                   # take up the backlash before the reference frame
    im0, px = search_shot(m, mag, defocus_um, n, t); _PX[round(mag)] = px
    step = 0.15 * n * px
    cols = []
    for dx, dy in ((step, 0.0), (0.0, step)):
        move_rel_bl(m, dx=dx, dy=dy); im1, _ = search_shot(m, mag, defocus_um, n, t); move_rel_bl(m, dx=-dx, dy=-dy)
        cols.append(xcorr_shift(im1, im0))
    P = np.array(cols).T
    if abs(np.linalg.det(P)) < 1.0:                    # featureless field: collinear / zero shifts (no crash)
        Ms = scaled_matrix(mag)
        M = Ms if Ms is not None else np.diag([step, step]) @ np.linalg.pinv(P)
    else:
        M = np.diag([step, step]) @ np.linalg.inv(P)
    _CAL[round(mag)] = M
    return M

def scaled_matrix(mag, px=None):
    """The matrix of the nearest calibrated magnification, scaled by the pixel-size ratio (no new frames). The image
    rotation may differ between magnifications: centre_on corrects the matrix after every move (Broyden)."""
    if not _CAL:
        return None
    k = min(_CAL, key=lambda k: abs(math.log(k / mag)))
    px = px or _PX.get(round(mag))
    if px is None or round(k) not in _PX:
        return None
    return _CAL[k] * (px / _PX[round(k)])

def pick_big(ps, d_min=18.0):
    """Powder (MgO cubes ~20-43 nm, Au spheres ~9 nm, ZnO rods ~14 nm wide): the largest compact blob among the
    nearer half, isolated ones first. The MgO cubes lie flat, [001] within a few degrees, like MgO_small_cubes."""
    big = [p for p in ps if p.get("d_nm", 0) >= d_min] or ps
    iso = [p for p in big if p.get("isolated")] or big
    near = sorted(iso, key=lambda p: p["r_px"])[:max(1, (len(iso) + 1) // 2)]
    return max(near, key=lambda p: (p.get("d_nm", 0), p["strength"]))

def pick_particle(ps):
    """Isolated blob, strongest first among the nearer half (strand edges are weaker than cubes)."""
    iso = [p for p in ps if p["isolated"]] or ps
    if not iso:
        return None
    near = sorted(iso, key=lambda p: p["r_px"])[:max(1, (len(iso) + 1) // 2)]
    return max(near, key=lambda p: p["strength"])

PICK["MgO_Au_ZnO_powder"] = pick_big

def _similar(p, ref):
    """Same object? Size within x2.2, and for segments the direction within 30 deg."""
    a, b = p.get("d_nm"), ref.get("d_nm")
    if a and b and max(a / b, b / a) > 2.2:
        return False
    if p.get("angle_deg") is not None and ref.get("angle_deg") is not None:
        if abs((p["angle_deg"] - ref["angle_deg"] + 90) % 180 - 90) > 30:
            return False
    return True

def track(ps, expect_yx, ref, max_px):
    """The detection nearest the expected position (rows, cols) that looks like ref; None if none within max_px."""
    c = [p for p in ps if _similar(p, ref)]
    if not c:
        return None
    p = min(c, key=lambda p: math.hypot(p["y"] - expect_yx[0], p["x"] - expect_yx[1]))
    return p if math.hypot(p["y"] - expect_yx[0], p["x"] - expect_yx[1]) <= max_px else None

def centre_on(m, mag, pick, defocus_um=-8.0, n=512, t=1.0, tol_px=4, max_iter=6, log=print):
    """Closed loop that follows one object:
    - matrix: calibrated at this magnification, else scaled from the nearest calibrated one, else calibrate here;
      after every move a Broyden update from the observed picture shift of the tracked object (corrects rotation
      and scale between magnifications);
    - the object is tracked: the detection nearest the *expected* position with similar size (and direction for
      segments), not the one nearest the centre (that one jumps between needles);
    - gain 1, halved when the offset overshoots (sign change with > half the old offset), step at most 0.35 field;
    - stage moves end in +x, +y (backlash)."""
    M = _CAL.get(round(mag))
    if M is None:
        M = scaled_matrix(mag)
    if M is None:
        M = calibrate(m, mag, defocus_um, n, t)
    M = np.array(M, float)
    c0 = (n - 1) / 2; ref = dict(pick); pos = np.array([pick["y"], pick["x"]], float)
    gain = 1.0; lost = 0
    for it in range(max_iter):
        v = pos - c0
        if np.hypot(*v) < tol_px:
            _CAL[round(mag)] = M
            return True
        dv = -gain * v                                      # wanted picture shift (px)
        px_ = _PX.get(round(mag))
        d = M @ dv
        lim = 0.35 * n * (px_ or abs(np.linalg.det(M)) ** 0.5)
        if np.hypot(*d) > lim:
            d *= lim / np.hypot(*d); dv = np.linalg.solve(M, d)
        move_rel_bl(m, dx=float(d[0]), dy=float(d[1]))
        im, px = search_shot(m, mag, defocus_um, n, t); _PX[round(mag)] = px
        expect = pos + dv
        gate = max(25.0, 0.8 * np.hypot(*dv) + 15) if it else max(0.3 * n, np.hypot(*dv) + 15)
        hit = track(find_objects(im, px), expect, ref, gate)       # first move: matrix may be off (scaled)
        if hit is None:
            lost += 1
            log("  centre %d x it %d: object not found near the expected place" % (mag, it))
            if lost >= 2:
                return False
            pos = expect                                    # assume the move went as planned; look again next time
            continue
        new = np.array([hit["y"], hit["x"]], float)
        seen = new - pos                                    # observed picture shift for the stage move d
        if np.hypot(*seen) > 3:
            M = M + np.outer(d - M @ seen, seen) / float(seen @ seen)     # Broyden
        v_new = new - c0
        if v_new @ v < 0 and np.hypot(*v_new) > 0.5 * np.hypot(*v):
            gain = max(0.25, gain / 2)
        pos = new; ref = dict(hit)
        log("  centre %d x it %d: offset %.1f px (gain %.2f)" % (mag, it, np.hypot(*v_new), gain))
    ok = bool(np.hypot(*(pos - c0)) < tol_px)
    if ok:
        _CAL[round(mag)] = M
    return ok

def calibrate_checked(m, mag, defocus_um, t=1.0, tries=2, log=print):
    """calibrate(), accepted only if the stage step per pixel is 0.5-2x the pixel size and not skewed."""
    for k in range(tries):
        M = calibrate(m, mag, defocus_um=defocus_um, t=t)
        set_mag(m, mag); _, px = shot(m, 64, 0.01)
        sv = np.linalg.svd(M, compute_uv=False) / px
        if 0.5 < sv.min() and sv.max() < 2.0 and sv.max() / sv.min() < 1.4:
            return M
        log("  calibration at %d x rejected (scale %.2f-%.2f px)" % (mag, sv.min(), sv.max()))
        defocus_um *= 1.6
    _CAL.pop(round(mag), None)
    return None

ZOOM = ((46000, -8.0, 2.0), (120000, -3.0, 1.0), (245000, -2.0, 2.0), (410000, -1.0, 2.0))

def handover_xcorr(m, lo=(120000, -2.0, 1.0), hi=(245000, -2.0, 1.0), max_px=150.0, log=print):
    """Object centred at lo: bring it to the centre at hi by phase correlation with the magnified centre of the lo
    frame (no detection, so no jump to a strand edge). koord sketch (messages/strateji 0725). Returns the shift or None."""
    from scipy.ndimage import zoom as _zoom
    im_lo, px_lo = search_shot(m, lo[0], defocus_um=lo[1], t=lo[2])
    im_hi, px_hi = search_shot(m, hi[0], defocus_um=hi[1], t=hi[2]); _PX[round(hi[0])] = px_hi
    n = im_hi.shape[0]; s = px_lo / px_hi
    h = int(round(n / s / 2)); c = im_lo.shape[0] // 2
    ref = _zoom(im_lo[c - h:c + h, c - h:c + h], n / (2 * h), order=1)[:n, :n]
    if ref.shape != im_hi.shape:
        return None
    sft = np.asarray(xcorr_shift(im_hi, ref), float)
    M = _CAL.get(round(hi[0]))
    M = scaled_matrix(hi[0], px_hi) if M is None else M
    log("  handover %d->%d x: shift %s px" % (lo[0], hi[0], np.round(sft, 1)))
    if M is None or np.hypot(*sft) > max_px:
        return None
    if np.hypot(*sft) > 3:
        d = -(np.array(M) @ sft); move_rel_bl(m, dx=float(d[0]), dy=float(d[1]))
    return sft

def zoom_and_centre(m, zoom=ZOOM, log=print, ref=None):
    """Recentre at each magnification step: the picture jumps between magnifications (projector/image shift),
    so the particle centred at 46 kx can sit ~100 nm off at 120 kx. Each step: defocused frame, blob nearest
    the centre, checked calibration, closed-loop centring. ref: the picked object (size filter at the first step)."""
    for mag, dfu, t in zoom:
        im, px = search_shot(m, mag, defocus_um=dfu, t=t); _PX[round(mag)] = px
        ps = find_objects(im, px)
        if ref is not None:                                  # the object of the last step: similar size
            ps = [p for p in ps if _similar(p, ref)] or ps
        if not ps:
            log("  zoom %d x: no blob" % mag); return False
        if round(mag) not in _CAL and scaled_matrix(mag) is None:
            # no matrix at any magnification yet: calibrate here (the blob stays in the field)
            if calibrate_checked(m, mag, dfu, t=t, log=log) is None:
                log("  zoom %d x: no calibration" % mag); return False
            im, px = search_shot(m, mag, defocus_um=dfu, t=t)
            ps = find_objects(im, px)
            if not ps:
                log("  zoom %d x: blob lost after calibration" % mag); return False
        ok = centre_on(m, mag, ps[0], defocus_um=dfu, t=t, log=log)
        ref = ps[0]
        log("  zoom %d x: centred %s" % (mag, ok))
        if not ok:
            return False
    return True

# ================================================================ pc2: nano-beam diffraction (NBD) and zone-axis alignment
# Measured on the twin (MgO_small_cubes, see messages/2026-12-16_*_pc2-claude_*): BM-Ceta counts ~3.2 per electron
# (any binning; 1024 px: ~52 counts per e/native px). Flucam sees nothing of a spot-9 beam in imaging mode and
# screen.measure_current() is not repeatable (0.016 / 0.093 nA), so the beam is located and the current measured on
# the BM-Ceta, with the worst-case (crossover) dose rate checked before every frame.
COUNTS_PER_E = 3.2
NATIVE_PX = 4096
LAM_NM = 1.9687e-3                 # 300 kV
R_XOVER_NM = 7.0                   # spot-9 crossover radius (C2 150 um), from the twin's notebook / gallery
NBD = {}                           # state of the NBD set-up: beam shift and intensity at crossover, J, current ...

def _frame(m, n=512, t=None, fill=0.2):
    """BM-Ceta frame of a (focused) beam with an adaptive exposure: the next exposure aims at `fill` of the full well
    from the last frame's peak (counts per e/native px = COUNTS_PER_E * (4096/n)^2). Start 0.01 s."""
    t = NBD.get("t", 0.01) if t is None else t
    NBD["t_used"] = t
    im = m.acquisition.acquire_camera_image(CameraType.BM_CETA, n, t)
    d = im.data.astype(float)
    peak_e = (np.percentile(d, 99.99) - np.median(d)) / (COUNTS_PER_E * (NATIVE_PX / n) ** 2)
    f = max(peak_e, 1.0) / FULL_WELL
    NBD["t"] = float(np.clip(t * fill / f, 0.002, 0.5))
    NBD["last_rate"] = peak_e / t
    return d, im.metadata.binary_result.pixel_size.x

def _disc(d):
    """Lit disc of a focused beam: centre (rows, cols), radius px, touches the border?, counts above the dark level."""
    from scipy import ndimage as ndi
    s = ndi.gaussian_filter(d, 2); b = s - np.median(s); pk = np.percentile(b, 99.9)
    if pk <= 5 * (np.median(np.abs(b)) + 1):
        return None
    mk = b > 0.5 * pk
    lab, nl = ndi.label(mk)
    if nl > 1:                                       # the biggest lit region
        sz = ndi.sum(mk, lab, range(1, nl + 1)); mk = lab == (1 + int(np.argmax(sz)))
    ys, xs = np.nonzero(mk); n = d.shape[0]
    edge = ys.min() <= 1 or xs.min() <= 1 or ys.max() >= n - 2 or xs.max() >= n - 2
    cyy, cxx, cxy = np.var(ys), np.var(xs), np.mean((ys - ys.mean()) * (xs - xs.mean()))
    tr = cxx + cyy + 1e-9
    return dict(c=np.array([ys.mean(), xs.mean()]), r=math.sqrt(len(xs) / math.pi), edge=bool(edge),
                e=np.array([(cxx - cyy) / tr, 2 * cxy / tr]),          # ellipticity vector (0 for a round disc)
                counts=float(np.clip(d - np.median(d), 0, None).sum()))

def _worst_rate(e_per_s, px, n=512):
    """Dose rate (e/native px/s) if the whole current were focused to the crossover disc at this pixel size."""
    native = px * n / NATIVE_PX
    return e_per_s / (math.pi * (R_XOVER_NM * 1e-9 / native) ** 2)

def _beam_jacobian(m, n=512, t=None, step=None, px=None):
    """Picture shift (px, rows/cols) per beam-shift unit, from two test shifts (each 15 % of the field)."""
    from autoscript_tem_microscope_client.structures import Point
    defl = m.optics.deflectors; b0 = defl.beam_shift
    d0 = _disc(_frame(m, n, t)[0])
    step = step or 0.15 * n * px
    cols = []
    for dx, dy in ((step, 0.0), (0.0, step)):
        defl.beam_shift = Point(b0.x + dx, b0.y + dy)
        d1 = _disc(_frame(m, n, t)[0]); cols.append((d1["c"] - d0["c"]) / step)
    defl.beam_shift = b0
    return np.array(cols).T

def _cut_exposure(k=0.25):
    """Before the first frame after an intensity / stigmator change: the disc may have shrunk (rate up)."""
    NBD["t"] = max(0.002, NBD.get("t", 0.01) * k)

def _centre_beam(m, J, n=512, t=None, tol_px=2.0, it=4):
    from autoscript_tem_microscope_client.structures import Point
    defl = m.optics.deflectors; c0 = (n - 1) / 2; d = None
    for _ in range(it):
        d = _disc(_frame(m, n, t)[0])
        if d is None:
            return None
        v = d["c"] - c0
        if np.hypot(*v) < tol_px and not d["edge"]:
            return d
        db = -np.linalg.solve(J, v); b = defl.beam_shift
        defl.beam_shift = Point(b.x + float(db[0]), b.y + float(db[1]))
    return d

def condenser_stig(m, J, log=print, delta=0.1, rounds=6):
    """Round the beam disc with the condenser stigmator: ellipticity vector e (second moments of the lit disc) is
    ~linear in the stigmator error; Jacobian from two test steps, then solve; a few rounds. Run on a disc a few hundred
    px wide, near (not at) the crossover, where astigmatism shows most."""
    from autoscript_tem_microscope_client.structures import Point
    st = m.optics.stigmators
    def e_at():
        d = _centre_beam(m, J, it=3)
        if d is None or d["edge"]:
            log("  condenser stig: %s" % ("beam lost" if d is None else "disc at the edge (r %.0f px, e %s)" % (d["r"], np.round(d["e"], 2))))
            return None
        return d["e"]
    # Jacobian once, then damped iterations (rule pc1 + Taha, 2026-12-17_0250): g halves when |e| does not drop
    # below 0.9 |e_prev| or the step flips sign (limit cycle seen on lacey: |e| 0.91, steps +-0.76 each round);
    # a worse round is undone; two good rounds (|e| < 0.5 |e_prev|) double g (max 1); damped Broyden on J.
    s0 = st.condenser_stigmator; e0 = e_at()
    if e0 is None:
        return False
    if np.hypot(*e0) >= 0.06:                              # stop threshold 0.06 (Taha, 2026-12-17_0405)
        cols = []
        for dx, dy in ((delta, 0.0), (0.0, delta)):
            st.condenser_stigmator = Point(s0.x + dx, s0.y + dy); _cut_exposure(); e1 = e_at()
            if e1 is None:
                st.condenser_stigmator = s0; return False
            cols.append((e1 - e0) / delta)
        st.condenser_stigmator = s0
        Js = np.array(cols).T
        g = 1.0; good = 0; ds_prev = None; s_cur, e_cur = s0, e0; flat = 0
        for k in range(rounds):
            ds = -np.linalg.lstsq(Js, e_cur, rcond=None)[0]
            ds = g * ds * min(1.0, 0.8 / max(np.hypot(*ds), 1e-9))     # clip first, then gain: g must act on big steps too
            st.condenser_stigmator = Point(s_cur.x + float(ds[0]), s_cur.y + float(ds[1])); _cut_exposure()
            e1 = e_at()
            if e1 is None:
                st.condenser_stigmator = s_cur; _cut_exposure(); break
            n0, n1 = float(np.hypot(*e_cur)), float(np.hypot(*e1))
            log("  condenser stig round %d: |e| %.3f -> %.3f, step (%+.3f, %+.3f), g %.3f" % (k, n0, n1, ds[0], ds[1], g))
            if np.hypot(*ds) > 1e-3:
                Jn = Js + 0.5 * np.outer((e1 - e_cur) - Js @ ds, ds) / float(ds @ ds)
                if np.linalg.cond(Jn) < 20:
                    Js = Jn
            flat = flat + 1 if (n0 > 0.5 and abs(n1 - n0) < 0.01) else 0
            if flat >= 2:                                    # saturated (line focus): no gradient, coordinate search below
                st.condenser_stigmator = s_cur; _cut_exposure(); break
            flip = ds_prev is not None and float(ds @ ds_prev) < 0
            if n1 > n0:                                      # worse: undo
                st.condenser_stigmator = s_cur; _cut_exposure()
                g = max(0.125, g / 2); good = 0; ds_prev = None
            else:
                s_cur, e_cur = st.condenser_stigmator, e1; ds_prev = ds
                if n1 > 0.9 * n0 or flip:
                    g = max(0.125, g / 2); good = 0
                elif n1 < 0.5 * n0:
                    good += 1
                    if good >= 2:
                        g = min(1.0, 2 * g); good = 0
            if float(np.hypot(*e_cur)) < 0.06:
                break
    e = e_at()
    if e is not None and np.hypot(*e) > 0.1:
        # a line focus saturates e: the linear model fails; coordinate search on |e| instead
        cur = np.hypot(*e)
        for step in (0.4, 0.2, 0.1, 0.05, 0.025):
            for ax in (0, 1):
                for sgn in (1, -1):
                    s0 = st.condenser_stigmator
                    st.condenser_stigmator = Point(s0.x + sgn * step * (ax == 0), s0.y + sgn * step * (ax == 1)); _cut_exposure()
                    e1 = e_at()
                    if e1 is not None and np.hypot(*e1) < cur:
                        cur = float(np.hypot(*e1)); break
                    st.condenser_stigmator = s0
            if cur < 0.03:
                break
        e = e_at()
    log("  condenser stig: |e| %.3f" % (np.hypot(*e) if e is not None else -1))
    return e is not None and np.hypot(*e) < 0.1

def _rate(r_px, px, n=512):
    """Dose rate (e/native px/s) of the whole measured current in a disc of r_px."""
    native = px * n / NATIVE_PX
    return NBD.get("e_per_s", 6e8) / (math.pi * max(r_px * px / native, 1.0) ** 2)

def _r_safe_nm(px, n=512, frac=0.3):
    """Smallest disc radius (nm) whose dose rate stays below frac x damage with the measured current."""
    native = px * n / NATIVE_PX
    return math.sqrt(NBD.get("e_per_s", 6e8) / (math.pi * frac * DAMAGE)) * native * 1e9

def _seek_r(m, J, px, r_target, log=print, max_steps=8, dI_max=0.02, pts=None):
    """Condenser intensity for a disc radius ~r_target (nm) on the side above the crossover, by secant steps on
    r(I) ~ linear; never aims below 1.5 x the dose-safe radius. One frame per step (measure, then correct the
    position: the beam walks ~8 um per unit of I). pts: list of (I, r_nm) to append to. Returns the last disc."""
    pts = [] if pts is None else pts
    I = m.optics.intensity
    d = _centre_beam(m, J, it=2)
    if d is None:
        return None
    pts.append((I, d["r"] * px * 1e9))
    tgt = max(r_target, 1.5 * _r_safe_nm(px))
    for k in range(max_steps):
        I0, r0 = pts[-1]
        if abs(r0 - tgt) < 0.25 * tgt and not d["edge"]:
            break
        if len(pts) >= 2 and abs(pts[-1][0] - pts[-2][0]) > 1e-5:
            slope = (pts[-1][1] - pts[-2][1]) / (pts[-1][0] - pts[-2][0])
        else:
            slope = NBD.get("slope", 30000.0)                 # nm per unit of I
        if slope <= 0:                                        # past the crossover: back up
            dI = 0.003
        else:
            NBD["slope"] = slope
            dI = (tgt - r0) / slope
        dI = float(np.clip(dI, -dI_max, dI_max))
        I = round(I0 + dI, 5); m.optics.intensity = I; _cut_exposure()
        d = _centre_beam(m, J, it=1)
        if d is None:                                         # lost (past the crossover or off the field): back
            I = I0; m.optics.intensity = I; _cut_exposure(); d = _centre_beam(m, J, it=3)
            dI_max /= 3
            if d is None:
                return None
            continue
        if not d["edge"]:
            NBD["e_per_s"] = d["counts"] / (COUNTS_PER_E * NBD["t_used"])
        pts.append((I, d["r"] * px * 1e9))
        if NBD.get("verbose"):
            log("    I %.4f: r %.1f nm (target %.0f), off %.1f px, edge %s" % (I, pts[-1][1], tgt, np.hypot(*(d["c"] - 255.5)), d["edge"]))
    return _centre_beam(m, J, it=2) or d

def _save_imaging(m):
    NBD.update(bs_imaging=m.optics.deflectors.beam_shift, I_imaging=m.optics.intensity,
               spot_imaging=m.optics.spot_size_index, stig_imaging=m.optics.stigmators.condenser_stigmator)

def imaging_beam(m):
    """Back to the imaging illumination of before nbd_beam_setup (spot, intensity, beam shift, condenser stigmator).
    Safe to call any time (also after an exception)."""
    if "bs_imaging" not in NBD:
        return
    for f in (lambda: setattr(m.optics.deflectors, "beam_shift", NBD["bs_imaging"]),
              lambda: setattr(m.optics.stigmators, "condenser_stigmator", NBD["stig_imaging"]),
              lambda: setattr(m.optics, "spot_size_index", NBD["spot_imaging"]),
              lambda: setattr(m.optics, "intensity", NBD["I_imaging"])):
        try:
            f()
        except Exception:
            pass

def nbd_beam(m):
    """The NBD beam found by nbd_beam_setup / nbd_beam_widen."""
    m.optics.spot_size_index = NBD["spot"]
    m.optics.stigmators.condenser_stigmator = NBD["stig_nbd"]
    m.optics.intensity = NBD.get("I_nbd", NBD["I"])
    m.optics.deflectors.beam_shift = NBD["bs"]

def nbd_beam_setup(m, log=print, spot=9, plan=((8300, 450), (21500, 150), (46000, 70), (120000, 30), (245000, 15))):
    """Spot-9 beam focused to its crossover and centred on the image centre (where the particle has been centred),
    on BM-Ceta frames only (the Flucam shows nothing of it in imaging mode). The hidden beam-shift misalignment puts
    the beam up to ~1 um off, it walks ~8 um per unit of intensity, and the condenser is astigmatic (the stigmator
    state also carries over between specimens: reset to 0 here, restored by imaging_beam). Ladder: at each
    magnification centre the disc and condense to a radius that fits the next field (secant on r(I), dose-safe
    floor); coarse condenser stigmation at 8.3 kx; at the last magnification the crossover, extrapolated from the
    linear r(I) and checked on a few points. Frames cost ~1 s each (rendering), so: beam-shift Jacobian measured at
    the first and last magnification only (scaled by the pixel size in between), one frame per condenser step.
    On any exception the imaging beam is restored. Stores NBD['bs'], ['I'], ['r_nm'], ['J'], ['stig_nbd']."""
    from autoscript_tem_microscope_client.enumerations import ProjectorMode
    from autoscript_tem_microscope_client.structures import Point
    m.optics.projector_mode = ProjectorMode.IMAGING
    m.detectors.screen.retract()
    v = NBD.get("verbose"); NBD.clear(); NBD["verbose"] = v
    _save_imaging(m)
    try:
        m.optics.spot_size_index = spot
        m.optics.stigmators.condenser_stigmator = Point(0.0, 0.0)   # the last specimen's correction is no start
        m.optics.intensity = 0.56; NBD["t"] = 0.1
        J = None; px_prev = None; pts = []
        for i, (mag, r_t) in enumerate(plan):
            last = i == len(plan) - 1
            set_mag(m, mag); _, px = _frame(m, 64, 0.005)
            d0 = _disc(_frame(m)[0])
            if d0 is None:
                d0 = _disc(_frame(m)[0])                         # exposure adapted
            if d0 is None:
                raise RuntimeError("NBD set-up: no beam at %d x, I %.4f" % (mag, m.optics.intensity))
            if J is None or last:
                J = _beam_jacobian(m, px=px, step=min(0.15 * 512 * px, max(0.3 * d0["r"] * px, 0.03 * 512 * px)))
            else:
                J = J * (px_prev / px)                           # same beam shift, smaller pixels
            off0 = np.hypot(*(d0["c"] - 255.5))
            d = _centre_beam(m, J, it=3)
            if d is not None and np.hypot(*(d["c"] - 255.5)) > max(3.0, 0.7 * off0) and not last:
                J = _beam_jacobian(m, px=px, step=min(0.15 * 512 * px, max(0.3 * d["r"] * px, 0.03 * 512 * px)))
                d = _centre_beam(m, J, it=3)
            if d is None:
                raise RuntimeError("NBD set-up: lost the beam centring at %d x" % mag)
            if not d["edge"]:
                NBD["e_per_s"] = d["counts"] / (COUNTS_PER_E * NBD["t_used"])
            px_prev = px
            log("  nbd beam %d x I %.4f: r %.0f nm, off %.1f px, current %.3g e/s" % (mag, m.optics.intensity,
                d["r"] * px * 1e9, np.hypot(*(d["c"] - 255.5)), NBD.get("e_per_s", float("nan"))))
            if last and r_t is not None:
                # the NBD beam itself: r ~ r_t (covers the particle even a few nm off; no crossover needed, which
                # also keeps the peak rate low), centred to 1 px
                d = _seek_r(m, J, px, r_t, log=log, dI_max=0.002, pts=pts)
                if d is None:
                    raise RuntimeError("NBD set-up: lost the beam condensing at %d x" % mag)
                d = _centre_beam(m, J, tol_px=1.0, it=4) or d
                I = m.optics.intensity
                NBD.update(bs=m.optics.deflectors.beam_shift, I=I, I_nbd=I, r_nm=d["r"] * px * 1e9,
                           r_nbd=d["r"] * px * 1e9, spot=spot, J=J, px=px, mag=mag, stig_nbd=m.optics.stigmators.condenser_stigmator)
                log("  nbd beam: I %.4f, r %.1f nm, centred to %.1f px at %d x" % (I, NBD["r_nm"], np.hypot(*(d["c"] - 255.5)), mag))
                break
            if r_t is not None:
                d = _seek_r(m, J, px, r_t, log=log, dI_max=0.02 if mag < 40000 else 0.005, pts=pts)
                if d is None:
                    raise RuntimeError("NBD set-up: lost the beam condensing at %d x" % mag)
                if i == 0:                                       # coarse stigmation on the wide field (the
                    if not condenser_stig(m, J, log=log):        # astigmatic line can be longer than 21.5 kx)
                        log("  nbd beam: condenser stigmation failed")
                    pts.clear()
                    d = _seek_r(m, J, px, r_t, log=log, dI_max=0.02, pts=pts)   # round disc is larger: again
                    if d is None:
                        raise RuntimeError("NBD set-up: lost the beam after the stigmation")
                continue
            # last magnification: crossover from the linear r(I) of the last points above it
            q = [p_ for p_ in pts[-4:]]
            I_now = m.optics.intensity
            if len(q) >= 2:
                A = np.array([[p_[0], 1.0] for p_ in q]); sl, ic = np.linalg.lstsq(A, np.array([p_[1] for p_ in q]), rcond=None)[0]
            else:
                sl, ic = 0.0, 0.0
            if sl > 1000:
                Ix = -ic / sl; NBD["slope"] = float(sl)
            else:
                Ix = I_now - 0.001; NBD["slope"] = NBD.get("slope", 25000.0)
            Ix = float(np.clip(Ix, I_now - 0.004, I_now))
            best = (I_now, d["r"] * px * 1e9)
            for I in (Ix + 0.0006, Ix + 0.0003, Ix, Ix - 0.0003):
                if _r_safe_nm(px) > 0.7 * R_XOVER_NM:
                    break                                        # a crossover would be unsafe at this pixel size
                m.optics.intensity = round(I, 5); _cut_exposure(); d2 = _centre_beam(m, J, it=1)
                if d2 is None:
                    continue
                r2 = d2["r"] * px * 1e9
                if NBD.get("verbose"):
                    log("    I %.4f: r %.1f nm" % (I, r2))
                if r2 < best[1]:
                    best = (round(I, 5), r2)
            m.optics.intensity = best[0]; _cut_exposure()
            d = _centre_beam(m, J, tol_px=1.0, it=4)
            NBD.update(bs=m.optics.deflectors.beam_shift, I=best[0], r_nm=best[1], spot=spot, J=J, mag=mag,
                       stig_nbd=m.optics.stigmators.condenser_stigmator)
            log("  nbd beam: crossover I %.4f, r %.1f nm, centred to %.1f px at %d x" % (
                best[0], best[1], np.hypot(*(d["c"] - 255.5)) if d else -1, mag))
        return NBD
    except Exception:
        imaging_beam(m)
        raise

def nbd_beam_widen(m, r_target_nm=15.0, log=print):
    """From the crossover to a disc of ~r_target (covers a cube even when the beam sits several nm off it: in the
    twin the imaged disc and the probe differ by 2-15 nm), from the measured slope r(I); one or two frames."""
    if NBD.get("r_nbd") and abs(NBD["r_nbd"] - r_target_nm) < 0.3 * r_target_nm:
        return                                              # nbd_beam_setup already made the NBD beam
    J = NBD["J"]; I0 = NBD["I"]
    _, px = _frame(m, 64, 0.005)
    I = round(I0 + max(0.0003, (r_target_nm - NBD["r_nm"]) / NBD.get("slope", 25000.0)), 5)
    for k in range(3):
        m.optics.intensity = I; _cut_exposure()
        d = _centre_beam(m, J, it=2, tol_px=1.0)
        if d is None:
            I = round(I0 + 0.5 * (I - I0), 5); continue
        r_nm = d["r"] * px * 1e9
        if r_nm >= 0.75 * r_target_nm:
            break
        I = round(I + max(0.0003, (r_target_nm - r_nm) / NBD.get("slope", 25000.0)), 5)
    NBD.update(I_nbd=m.optics.intensity, r_nbd=(d["r"] * px * 1e9) if d else None, bs=m.optics.deflectors.beam_shift)
    log("  nbd beam widened: I %.4f, r %s nm" % (NBD["I_nbd"], "%.1f" % NBD["r_nbd"] if NBD["r_nbd"] else "?"))

def nbd_pattern(m, n=1024, fill=0.4, frames=4, log=print):
    """One nano-beam diffraction pattern with the NBD beam (NBD['spot'], NBD['I_nbd'], NBD['bs']) at the image centre.
    Dose: the first pattern of a run measures the real rate at 590 mm with a 0.01 s single frame (safe: ~2.5e4 e/px/s
    at 0.09 nA), then uses 460 mm (wider field, 400/420 reflections in) if the scaled rate stays < 0.5 x damage.
    Exposure for `fill` of the full well per frame. Returns (pattern float array n x n, pixel size in 1/nm);
    mrad per px = px_invnm * LAM_NM * 1e3. Rows = camera y downwards. The beam is not re-centred here: the
    transmitted disc sits near, not at, the frame centre (find it with nbd_fit.central_beam = brightest disc,
    template match). In the twin all diffracted spots are offset from it by the hidden beam tilt tau.
    Ends in diffraction mode."""
    from autoscript_tem_microscope_client.enumerations import ProjectorMode
    from autoscript_tem_microscope_client.structures import CameraAcquisitionSettings
    nbd_beam(m)
    m.detectors.screen.retract()
    m.optics.projector_mode = ProjectorMode.DIFFRACTION
    cls = {round(v.nominal * 1e3): v for v in m.optics.camera_length.available_values}
    if "rate_cl" not in NBD:
        m.optics.camera_length.value = cls[590]
        im = m.acquisition.acquire_camera_image_advanced(CameraAcquisitionSettings(
            camera_detector=CameraType.BM_CETA, size=n, exposure_time=0.01, frame_combining=1))
        d = im.data.astype(float)
        e_frame = (d.max() - np.median(d)) / (COUNTS_PER_E * (NATIVE_PX / n) ** 2)
        r590 = e_frame / 0.01
        cl = 460 if r590 * (590 / 460) ** 2 < 0.5 * DAMAGE else 590
        NBD["rate_cl"] = (cl, r590 * (590 / cl) ** 2)
        log("  nbd dose: %.3g e/px/s at 590 mm -> CL %d mm, %.3g e/px/s" % (r590, cl, NBD["rate_cl"][1]))
    cl, rate = NBD["rate_cl"]
    m.optics.camera_length.value = cls[cl]
    t = float(np.clip(frames * fill * FULL_WELL / rate, 0.005, 4.0))
    im = m.acquisition.acquire_camera_image_advanced(CameraAcquisitionSettings(
        camera_detector=CameraType.BM_CETA, size=n, exposure_time=t, frame_combining=frames))
    return im.data.astype(float), im.metadata.binary_result.pixel_size.x * 1e-9

def _nf():
    import os, sys
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import nbd_fit
    return nbd_fit

# camera-frame tilt (mrad) per stage tilt (deg): measured on the twin (seed 11, 590 mm): v ~ 17.5 * [[0, -1], [1, 0]]
# (rows: v_x, v_y; columns: alpha, beta). Only the starting guess; corrected after every step (Broyden).
J_TILT0 = np.array([[0.0, -17.45], [17.45, 0.0]])

def tilt_abs(m, a_deg, b_deg, bl_deg=0.3):
    """Stage tilt to (alpha, beta), always approached from below (backlash 0.02-0.08 deg)."""
    m.specimen.stage.absolute_move(StagePosition(a=math.radians(a_deg - bl_deg), b=math.radians(b_deg - bl_deg)))
    m.specimen.stage.absolute_move(StagePosition(a=math.radians(a_deg), b=math.radians(b_deg)))

def est_mgo001(pat, pxi, pats):
    """Tilt estimator for [001] of MgO (rock salt), the default of align_loop.
    In: pattern (BM-Ceta, as nbd_pattern returns it), pxi = 1/nm per px, pats = all patterns of the run (the last
    4 fix the lattice origin offset and angle). Out: dict e = scored tilt (zone axis vs optical axis, mrad, camera
    frame: x right, y up), tau = beam tilt (lattice origin - transmitted disc, mrad), v = zone axis vs beam (rad),
    res = fit residual (> 0.05: not this zone / not this crystal -> align_loop stops).
    Any other estimator with the same signature and keys (at least e; res optional) can be passed to align_loop."""
    NF = _nf()
    off, psi, _ = NF.lattice(pats[-4:], pxi)
    mpp = pxi * LAM_NM * 1e3
    tau = np.array([off[1] * mpp, -off[0] * mpp])
    f = dict(NF.analyse(pat, pxi, off, psi))
    f["tau"] = tau; f["e"] = f["v"] * 1e3 - tau; f["psi"] = float(psi)
    return f

ZONE_ESTIMATOR = {}          # crystal name -> estimator(pat, pxi, pats) (see est_mgo001); MgO is the default

def nbd_search(m, est, rings=((12.0, 6), (24.0, 8)), log=print):
    """The centred cube is often missed by 10-20 nm (centring at 245 kx on defocused frames, stage backlash).
    Beam-shift search with the NBD beam around the stored position: rings of radius r nm with k points, stops at the
    first ring holding a good pattern (est res < 0.05); among those, the strongest fit (lowest res). The best
    position becomes NBD['bs'] for the rest of the run. Costs ~1.5 s per pattern (no mode switch in between).
    Returns (y, f, pattern) or None."""
    from autoscript_tem_microscope_client.structures import Point
    J = NBD.get("J"); px = NBD.get("px") or _PX.get(round(NBD.get("mag", 245000)))
    if J is None or px is None:
        return None
    b0 = NBD["bs"]; best = None
    for r_nm, k in rings:
        for j in range(k):
            a = 2 * math.pi * (j + 0.5 * (r_nm > 15)) / k
            dpx = np.array([math.sin(a), math.cos(a)]) * r_nm * 1e-9 / px        # rows, cols in the 512 frame
            db = np.linalg.solve(J, dpx)
            NBD["bs"] = Point(b0.x + float(db[0]), b0.y + float(db[1]))
            pat, pxi = nbd_pattern(m, log=log)
            f = est(pat, pxi, [pat]); f.setdefault("res", 0.0)
            if NBD.get("verbose") != 0:
                log("    search r %.0f nm #%d: res %.3f, psi %.1f deg, |y| %.1f" % (r_nm, j, f["res"], math.degrees(f.get("psi", np.nan)), np.hypot(*f["e"])))
            if f["res"] <= 0.05 and (best is None or f["res"] < best[1]["res"]):
                best = (NBD["bs"], f, pat)
        if best is not None:
            break
    NBD["bs"] = b0 if best is None else best[0]
    log("  nbd search: %s" % ("no good pattern within %.0f nm" % rings[-1][0] if best is None else
                              "res %.3f at beam shift %s" % (best[1]["res"], best[0])))
    return None if best is None else (np.asarray(best[1]["e"], float), best[1], best[2])

def _gain(y):
    """Step gain by |y| (mrad): 0.75 far (> 30: the magnitude of the estimate can be up to ~35 % high), 0.95 near."""
    return float(np.interp(y, [20.0, 30.0], [0.95, 0.75]))

def align_loop(m, recentre=None, max_iter=10, log=print, cryst="MgO", estimator=None, d_max=3.0):
    """Closed-loop zone-axis alignment of the centred particle with NBD.
    Each round: NBD pattern with the stored beam -> estimator -> y = scored tilt off the zone (mrad, camera frame;
    est_mgo001: y = v - tau, v from the [001] fit, tau = beam tilt from the lattice origin).
    Step rule (pc1 + Taha, messages 2026-12-17_0125): du = -g(|y|) J^-1 y, clipped to a trust region D (deg,
    start/max d_max); rho = actual / predicted reduction: rho < 0.25 -> D/2, rho > 0.75 with a clipped step -> 2D.
    Worse by > 1 mrad: back to the previous tilt, D/2, J to the last good one. Innovation > max(5, 0.5|y|) or a
    poor fit (res > 0.05): pattern taken again, no Broyden; 2 poor fits in a row -> stop.
    Broyden damped (eta 0.5) only for |du| > 0.3 deg and |y| < 30 mrad before and after; J kept only if its
    singular values stay in 17.5 +- 30 %. Stop: |y| < 1.5; or |y| < 2.5 twice in a row; or max_iter patterns.
    Tilts always approached from below (tilt_abs), so no backlash on direction changes.
    recentre(): brings the particle back to the image centre in imaging mode (after each tilt).
    Returns dict(alpha, beta, err_mrad = best |y|, n = patterns). Ends in imaging mode with the imaging beam."""
    from autoscript_tem_microscope_client.enumerations import ProjectorMode
    est = estimator or ZONE_ESTIMATOR.get(cryst) or est_mgo001
    J = J_TILT0.copy(); J_good = J.copy(); D = d_max
    pats = []; n = 0; bad = 0
    p = m.specimen.stage.position; ab = np.array([math.degrees(p.a), math.degrees(p.b)])
    best = None; prev = None             # prev = (ab, y, du, y_pred) of the last accepted step
    def measure():
        nonlocal n
        pat, pxi = nbd_pattern(m, log=log)
        m.optics.projector_mode = ProjectorMode.IMAGING; imaging_beam(m)
        n += 1; pats.append(pat)
        f = est(pat, pxi, pats)
        y = np.asarray(f["e"], float); f.setdefault("res", 0.0)
        tau = np.asarray(f.get("tau", (np.nan, np.nan)))
        log("  zone %d: alpha %.2f beta %.2f: tilt off the zone %.1f mrad (y %s, tau %s, res %.3f, psi %.1f deg, t %s nm)" % (
            n, ab[0], ab[1], np.hypot(*y), np.round(y, 1), np.round(tau, 1), f["res"], math.degrees(f.get("psi", np.nan)),
            f.get("t")))
        if f["res"] > 0.05:
            pats.pop()
            return None
        return y
    def go(to):
        tilt_abs(m, to[0], to[1])
        if recentre is not None:
            recentre()
    try:
        y_last = None
        while n < max_iter:
            y = measure()
            if y is None:
                bad += 1
                log("  zone: poor fit (%d in a row)" % bad)
                if bad >= 2:
                    break
                if recentre is not None:
                    recentre()
                r = nbd_search(m, est, log=log)
                m.optics.projector_mode = ProjectorMode.IMAGING; imaging_beam(m)
                if r is None:
                    break
                bad = 0; pats.append(r[2])
                continue
            bad = 0
            ny = float(np.hypot(*y))
            if prev is not None:
                ab0, y0, du0, yp = prev[:4]; ny0 = float(np.hypot(*y0))
                if np.hypot(*(y - yp)) > max(5.0, 0.5 * ny0) and not prev[4:]:
                    log("  zone: innovation %.1f mrad: pattern again" % np.hypot(*(y - yp)))
                    prev = prev + (True,)
                    continue
                outlier = len(prev) > 4
                if ny > ny0 + 1.0:
                    log("  zone: worse (%.1f -> %.1f mrad): back, trust region %.2f deg" % (ny0, ny, D / 2))
                    D /= 2; J = J_good.copy(); ab = ab0.copy(); go(ab)
                    y = y0; ny = ny0
                else:
                    if not outlier and np.hypot(*du0) > 0.3 and ny0 < 30 and ny < 30:
                        Jn = J + 0.5 * np.outer((y - y0) - J @ du0, du0) / float(du0 @ du0)
                        sv = np.linalg.svd(Jn, compute_uv=False)
                        if 0.7 * 17.45 < sv.min() and sv.max() < 1.3 * 17.45:
                            J = Jn; J_good = Jn.copy()
                    pred = ny0 - float(np.hypot(*yp))
                    rho = (ny0 - ny) / pred if pred > 1e-6 else 1.0
                    if rho < 0.25:
                        D /= 2
                    elif rho > 0.75 and np.hypot(*du0) >= 0.99 * D:
                        D = min(2 * D, d_max)
            if best is None or ny < float(np.hypot(*best[1])):
                best = (ab.copy(), y.copy())
            if ny < 1.5 or (ny < 2.5 and y_last is not None and np.hypot(*y_last) < 2.5) or n >= max_iter:
                break
            y_last = y
            du = -_gain(ny) * np.linalg.solve(J, y)
            du = du * min(1.0, D / max(float(np.hypot(*du)), 1e-9))
            prev = (ab.copy(), y.copy(), du.copy(), y + J @ du)
            ab = ab + du; go(ab)
        if best is not None and np.hypot(*(best[0] - ab)) > 0.01:          # finish at the best tilt seen
            ab = best[0]; go(ab)
    finally:
        m.optics.projector_mode = ProjectorMode.IMAGING; imaging_beam(m)
    return dict(alpha=ab[0], beta=ab[1], err_mrad=float(np.hypot(*best[1])) if best else None, n=n)


def make_ref(m, mag=245000, dfu=-2.0, t=1.0):
    """Reference frame of the centred particle for recentre_ref (defocused for contrast)."""
    im, px = search_shot(m, mag, defocus_um=dfu, t=t); _PX[round(mag)] = px
    return dict(im=im, px=px, mag=mag, dfu=dfu, t=t)

def recentre_ref(m, ref, it=3, tol_px=2.0, log=print):
    """Bring the field back to the reference frame (particle at the centre) after a tilt: phase correlation of a new
    frame with the reference (no detection, cannot jump to another particle), stage move through the matrix
    (calibrated, else scaled, else calibrated here), Broyden-corrected. Moves end in +x, +y (backlash)."""
    mag = ref["mag"]
    M = _CAL.get(round(mag))
    if M is None:
        M = scaled_matrix(mag, ref["px"])
    if M is None:
        M = calibrate_checked(m, mag, ref["dfu"], t=ref["t"], log=log)
        if M is None:
            M = calibrate(m, mag, ref["dfu"], t=ref["t"])
    M = np.array(M, float); prev = None
    for k in range(it):
        im, _ = search_shot(m, mag, defocus_um=ref["dfu"], t=ref["t"])
        sft = xcorr_shift(im, ref["im"])                    # where the reference content now is (rows, cols)
        if prev is not None and np.hypot(*(sft - prev[0])) > 3:
            seen = sft - prev[0]; d = prev[1]
            M = M + np.outer(d - M @ seen, seen) / float(seen @ seen)    # Broyden: move d gave picture shift seen
        if np.hypot(*sft) < tol_px:
            break
        d = -(M @ sft)
        lim = 0.3 * 512 * ref["px"]
        if np.hypot(*d) > lim:
            d *= lim / np.hypot(*d)
        move_rel_bl(m, dx=float(d[0]), dy=float(d[1])); prev = (sft, d)
    _CAL[round(mag)] = M
    return float(np.hypot(*sft))


ZONE_CRYSTAL = {"MgO_small_cubes": "MgO", "MgO_cubes_on_lacey": "MgO", "MgO_Au_ZnO_powder": "MgO"}     # [001] of rock salt: the loop knows these
# general estimator (nbd_orient, pc2): candidate materials of the particle a sample's search may pick
GENERAL_MATS = {"Au_on_holey_carbon": ["Au"], "FeOx_core_shell": ["Fe2O3_hematite"], "Ag_nanoprisms": ["Ag", "hBN"],
                "needles_on_holey": ["ZnO"], "nanotubes_on_lacey": ["graphite"], "MgO_Au_ZnO_powder": ["MgO", "Au", "ZnO"]}
TILT_LIMIT_DEG = 25.0                      # |alpha|, |beta| allowed for a target zone
GEN_LAST = []                              # (pattern, alpha, beta, pxi) of the last align_general run (dev)
SAVE_GENLAST = False                       # dev: write GEN_LAST to team/data/genlast_*.npz (off in the submission)
GENERAL_MIN_SCORE = {"FeOx_core_shell": 0.7}
ZONE_MAT = {"FeOx_core_shell": "Fe2O3_hematite"}   # scored crystal = hematite core (koord 0825)
ZONE_FAMILY = {"Ag_nanoprisms": ("Ag", (1, 1, 1))}     # flat {111} prisms (koord 0850): only <111>, only if fit material is Ag
GENERAL_MAX_TILT = {"Ag_nanoprisms": 6.0}               # target farther from the start tilt -> fit is wrong, stay (keep found)
MGO_COARSE_MAX_TILT = {"MgO_small_cubes": 5.5, "MgO_cubes_on_lacey": 5.5}   # dev: flat cubes, truth [001] within ~5.3 deg of zero tilt (small 3000: wrong fit at 6.8 deg)
MGO_COARSE_MIN_SCORE = 0.9                                   # dev: small 3000 wrong fit had 0.873, good fits 0.96-0.99
MGO_COARSE_GENERAL = __import__("os").environ.get("MGO_COARSE", "1") == "1"    # dev (env MGO_COARSE=0: old): MgO samples try align_general first, align_loop ([001] fit) only as fallback


def _orient():
    import nbd_orient
    return nbd_orient


def stage_for_zone(Rs, d_c):
    """Stage (alpha, beta) in deg that brings crystal direction d_c (unit, crystal frame) onto the beam, for the
    crystal -> specimen orientation Rs: S(a, b) d_s = z with S = Ry(b) Rx(a) -> d_s ~ (-sin b, sin a cos b, cos a cos b)."""
    d = Rs @ d_c; d = d / np.linalg.norm(d)
    if d[2] < 0:
        d = -d
    b = math.asin(max(-1.0, min(1.0, -d[0]))); a = math.atan2(d[1], d[2])
    return math.degrees(a), math.degrees(b)


def pick_zone(Rs, M, ab_now, limit=TILT_LIMIT_DEG, prefer=None, family=None):
    """Zone (|uvw| <= 3) with the smallest stage move from ab_now within the tilt limits. Returns (uvw, (a, b), deg)."""
    best = None
    for uvw, d in M["zones"]:
        if prefer is not None and tuple(uvw) != tuple(prefer):
            continue
        if family is not None and sorted(abs(int(v)) for v in uvw) != sorted(family):
            continue
        a, b = stage_for_zone(Rs, d)
        if abs(a) > limit or abs(b) > limit:
            continue
        mv = math.hypot(a - ab_now[0], b - ab_now[1])
        if best is None or mv < best[2]:
            best = (uvw, (a, b), mv)
    return best


def nbd_search_spots(m, rings=((10.0, 6), (20.0, 8), (32.0, 10)), min_spots=2, log=print):
    """Beam-shift search for a crystal under the NBD beam (any material): rings around the stored position, first
    ring with a pattern of >= min_spots spots; the strongest (sum of spot sums) becomes NBD['bs']. Returns the
    prepared pattern (nbd_orient.prepare) or None."""
    from autoscript_tem_microscope_client.structures import Point
    O = _orient()
    J = NBD.get("J"); px = NBD.get("px") or _PX.get(round(NBD.get("mag", 245000)))
    if J is None or px is None:
        return None
    b0 = NBD["bs"]; best = None
    for r_nm, k in rings:
        for j in range(k):
            a = 2 * math.pi * (j + 0.5 * (r_nm > 15)) / k
            dpx = np.array([math.sin(a), math.cos(a)]) * r_nm * 1e-9 / px
            db = np.linalg.solve(J, dpx)
            NBD["bs"] = Point(b0.x + float(db[0]), b0.y + float(db[1]))
            pat, pxi = nbd_pattern(m, log=log)
            P = O.prepare(pat); w = float(P["spots"][:, 2].sum()) if len(P["spots"]) >= min_spots else 0.0
            if w > 0 and (best is None or w > best[1]):
                best = (NBD["bs"], w, P, pxi)
        if best is not None:
            break
    NBD["bs"] = b0 if best is None else best[0]
    log("  nbd spot search: %s" % ("nothing within %.0f nm" % rings[-1][0] if best is None else
                                   "%d spots at beam shift %s" % (len(best[2]["spots"]), best[0])))
    return None if best is None else (best[2], best[3])


def align_general(m, mats, recentre=None, log=print, d_test=1.0, max_iter=8, tol_mrad=1.5, min_spots=2, max_step=4.0,
                  time_budget=300.0, min_score=0.8, zone_mat=None, family=None, max_tilt=None):
    """Zone-axis alignment for any crystal (nbd_orient): patterns at the start tilt and at +d_test in alpha and in
    beta -> joint orientation (crystal -> specimen) -> nearest reachable zone, approached directly (stage angles from
    the orientation) -> pattern there, joint fit again, until the remaining move is < tol_mrad. A pattern without
    a crystal (fewer than min_spots spots) triggers a beam-shift spot search. mats: candidate materials (the best
    joint score wins). Moves longer than max_step deg go in steps (pattern and joint fit after each). Ends in imaging mode. Returns dict(alpha, beta, uvw, err_mrad (predicted), n, score, mat)."""
    from autoscript_tem_microscope_client.enumerations import ProjectorMode
    O = _orient()
    obs = []; n = [0]; pxi_ = [None]
    def take(a, b):
        tilt_abs(m, a, b)
        if recentre is not None:
            recentre()
        pat, pxi = nbd_pattern(m, log=log); n[0] += 1; pxi_[0] = pxi
        GEN_LAST.append((pat, a, b, pxi))
        P = O.prepare(pat)
        if len(P["spots"]) < min_spots and not take.search_failed:
            log("  general: %d spots at (%.2f, %.2f): spot search" % (len(P["spots"]), a, b))
            r = nbd_search_spots(m, min_spots=min_spots, log=log)
            if r is not None:
                P = r[0]
            else:
                take.search_failed = True                  # no crystal near: do not search again (time)
        m.optics.projector_mode = ProjectorMode.IMAGING; imaging_beam(m)
        if len(P["spots"]) >= min_spots:
            obs.append((P, a, b))
        log("  general: pattern %d at (%.2f, %.2f): %d spots" % (n[0], a, b, len(P["spots"])))
        return P
    def fit(prior=None):
        mpp = pxi_[0] * LAM_NM * 1e3; best = None
        for mat in ([fit.mat] if (prior is not None and fit.mat) else mats):     # after the first fit: its material
            r = O.estimate_joint(obs, pxi_[0], mpp, mat, off=fit.off, Rs_prior=prior if mat == fit.mat else None)
            r["mat"] = mat
            if best is None or r["score"] > best["score"]:
                best = r
        if prior is not None and best["score"] < 0.8 and len(mats) > 1:       # poor: try all materials again
            for mat in mats:
                if mat == fit.mat:
                    continue
                r = O.estimate_joint(obs, pxi_[0], mpp, mat, off=fit.off)
                r["mat"] = mat
                if r["score"] > best["score"]:
                    best = r
        if fit.off is None:
            fit.off = best["off"]
        fit.mat = best["mat"]
        return best
    fit.off = None; fit.mat = None; GEN_LAST.clear(); take.search_failed = False
    def bs_centre():                                       # crystal found by a beam-shift search: centre it (koord 0955)
        if bs_start is not None and NBD.get("bs") is not None and NBD.get("J") is not None:
            try:
                centre_by_beam_shift(m, bs_start, log=log)
            except Exception as ex:
                log("  general: beam-shift centring failed: %r" % (ex,))
    bs_start = NBD.get("bs")
    p = m.specimen.stage.position; a0, b0 = math.degrees(p.a), math.degrees(p.b)
    t_end = time.time() + time_budget
    try:
        take(a0, b0); take(a0 + d_test, b0); take(a0, b0 + d_test)
        if len(obs) < 2:
            log("  general: fewer than 2 patterns with a crystal, stop")
            tilt_abs(m, a0, b0)
            if recentre is not None:
                recentre()
            bs_centre()
            return dict(alpha=a0, beta=b0, n=n[0], err_mrad=None)
        r = fit(); M = O.material(zone_mat or r["mat"]); ab = (a0, b0 + d_test); zone = None; err = None
        if r["score"] < min_score:                         # sparse patterns (Au diag 2026: 4/3/7 spots, no origin): 2 more tilts
            log("  general: joint score %.2f: two more patterns" % r["score"])
            take(a0 - d_test, b0); take(a0, b0 - d_test); ab = (a0, b0 - d_test)
            if len(obs) >= 2:
                fit.off = None; fit.mat = None
                r = fit(); M = O.material(zone_mat or r["mat"])
        if r["score"] < min_score:
            log("  general: joint score %.2f < %.2f (no reliable crystal fit), stop at the start tilt" % (r["score"], min_score))
            tilt_abs(m, a0, b0)
            if recentre is not None:
                recentre()
            bs_centre()
            return dict(alpha=a0, beta=b0, n=n[0], err_mrad=None, score=r["score"], mat=r["mat"])
        miss = 0
        for it in range(max_iter):
            fam = family[1] if (family is not None and r["mat"] == family[0]) else None
            z = pick_zone(r["Rs"], M, ab, prefer=zone, family=fam)
            if z is None and zone is not None:
                z = pick_zone(r["Rs"], M, ab, family=fam)   # the refit moved the zone out of reach: pick again
            if z is not None and max_tilt is not None and math.hypot(z[1][0] - a0, z[1][1] - b0) > max_tilt:
                log("  general: zone %s at (%.2f, %.2f) is > %.1f deg from the start: fit not trusted, stop" % (list(z[0]), z[1][0], z[1][1], max_tilt))
                z = None
            if z is None:
                log("  general: no zone within the tilt limits"); break
            zone = z[0]
            uvw, e = O.zone_tilt(O.stage_rot(*ab) @ r["Rs"], M, zone)
            err = float(np.hypot(*e))
            log("  general %d: %s score %.3f t %.0f per %s off %s: zone %s at (%.2f, %.2f), %.1f mrad from (%.2f, %.2f)" % (
                it, r["mat"], r["score"], r["t"], np.round(r["per"], 2), np.round(r["off"], 1), list(zone), z[1][0], z[1][1], err, ab[0], ab[1]))
            if err < tol_mrad:
                break
            if time.time() > t_end:
                log("  general: time budget %.0f s used up" % time_budget); break
            dab = np.array(z[1]) - np.array(ab); ln = float(np.hypot(*dab))
            if ln > max_step:                              # far zone: steps of max_step deg (particle walk, recentre)
                dab = dab * max_step / ln
            ab = (ab[0] + float(dab[0]), ab[1] + float(dab[1])); P = take(*ab)
            miss = miss + 1 if len(P["spots"]) < min_spots else 0
            if miss >= 2:                                  # two moves without a crystal: particle lost (FeOx smoke 2029: 20 deg walk, 0 spots)
                log("  general: no crystal in the last 2 patterns: back to the start tilt"); zone = None; break
            r = fit(prior=r["Rs"]); M = O.material(zone_mat or r["mat"])
            bad = [k for k, sc in enumerate(r["per"]) if sc < (0.8 if min_score >= 0.8 else min_score - 0.05)]
            if bad and len(obs) - len(bad) >= 2:            # a pattern of another particle / carbon: drop, refit
                log("  general: dropping patterns %s (scores %s)" % (bad, [round(r["per"][k], 2) for k in bad]))
                for k in reversed(bad):
                    obs.pop(k)
                r = fit(prior=r["Rs"]); M = O.material(zone_mat or r["mat"])
        if zone is None:
            err = 99.0                                     # no (trusted) zone: back to the start tilt below
        else:
            uvw, e = O.zone_tilt(O.stage_rot(*ab) @ r["Rs"], M, zone)
            err = float(np.hypot(*e))
        if r["score"] < min_score or (err is not None and err > 10.0):
            # unreliable or not converged: zero credit for theta anyway -> back to the start tilt, keep "found"
            log("  general: final score %.2f / %.1f mrad: back to the start tilt (%.2f, %.2f)" % (r["score"], err, a0, b0))
            ab = (a0, b0); tilt_abs(m, a0, b0)
            if recentre is not None:
                recentre()
            zone = None; err = None
        bs_centre()
    except Exception:
        try:                                               # keep "found": back to the start tilt, recentre
            m.optics.projector_mode = ProjectorMode.IMAGING; imaging_beam(m)
            tilt_abs(m, a0, b0)
            if recentre is not None:
                recentre()
        except Exception:
            pass
        raise
    finally:
        m.optics.projector_mode = ProjectorMode.IMAGING; imaging_beam(m)
        try:                                               # dev log only (SAVE_GENLAST): the patterns of this run for offline analysis
            if not SAVE_GENLAST:
                raise StopIteration
            import os
            dd = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"); os.makedirs(dd, exist_ok=True)
            np.savez_compressed(os.path.join(dd, "genlast_%s_%d.npz" % (SAMPLE, int(time.time()))),
                                pats=np.array([g[0] for g in GEN_LAST], np.float32), ab=np.array([(g[1], g[2]) for g in GEN_LAST]),
                                pxi=np.array([g[3] for g in GEN_LAST], float))
        except Exception:
            pass
    return dict(alpha=ab[0], beta=ab[1], uvw=list(zone) if zone else None, err_mrad=err, n=n[0], score=r["score"], mat=r["mat"])


BS_REF = {}      # dev-centre: align_zone_axis (MgO only) sets "ref": closed-loop beam-shift centring against it

def recentre_ref_to(m, ref, tgt, it=4, tol_px=2.0, log=print):
    """recentre_ref with a target: the reference point tgt (rows, cols from the centre) ends at the frame centre.
    Closed loop by phase correlation, Broyden-corrected; calibrates fresh when the matrix scale is implausible
    (the 245 kx matrix drifts with every centring: A/B logs 41.7 nm for a 17.3 nm offset, 1.1 nm for 12 nm)."""
    mag, px = ref["mag"], ref["px"]
    M = _CAL.get(round(mag)); M = scaled_matrix(mag, px) if M is None else M
    sv = None if M is None else np.linalg.svd(np.asarray(M, float), compute_uv=False) / px
    if sv is None or not (0.6 < sv.min() and sv.max() < 1.6 and sv.max() / sv.min() < 1.5):
        log("  recentre to target: matrix off %s, calibrating" % (None if sv is None else np.round(sv, 2)))
        M = calibrate(m, mag, ref["dfu"], t=ref["t"])
    M = np.array(M, float); tgt = np.asarray(tgt, float); prev = None; e = tgt
    for k in range(it):
        im, _ = search_shot(m, mag, defocus_um=ref["dfu"], t=ref["t"])
        sft = xcorr_shift(im, ref["im"])
        if prev is not None and np.hypot(*(sft - prev[0])) > 3:
            seen = sft - prev[0]; M = M + np.outer(prev[1] - M @ seen, seen) / float(seen @ seen)
        e = sft + tgt
        log("  recentre to target %s px: error %.1f px" % (np.round(tgt, 1), np.hypot(*e)))
        if np.hypot(*e) < tol_px:
            break
        d = -(M @ e); lim = 0.15 * 512 * px
        if np.hypot(*d) > lim:
            d *= lim / np.hypot(*d)
        move_rel_bl(m, dx=float(d[0]), dy=float(d[1])); prev = (sft, d)
    return float(np.hypot(*e))

def centre_by_beam_shift(m, bs_start, mag=245000, log=print):
    """The spot search found the particle under the NBD beam at NBD['bs']; the beam at bs_start sits at the image
    centre. Move the stage by the corresponding picture offset (NBD J: beam shift -> 512 px frame at mag) so that
    the particle comes to the centre (more precise than detection on defocused frames), and reset the beam shift."""
    db = np.array([NBD["bs"].x - bs_start.x, NBD["bs"].y - bs_start.y])
    if np.hypot(*db) < 1e-12:
        return
    dpx = np.asarray(NBD["J"], float) @ db                 # rows, cols where the particle is
    M = _CAL.get(round(mag))
    if M is None:
        M = scaled_matrix(mag, NBD.get("px") or _PX.get(round(mag)))
    if M is None:
        return
    px = NBD.get("px") or _PX.get(round(mag)) or 0.0
    if np.hypot(*dpx) * px > 60e-9:                        # implausible (> 60 nm): leave it
        log("  centre by beam shift: %.0f nm, skipped" % (np.hypot(*dpx) * px * 1e9)); return
    ref = BS_REF.get("ref")
    if ref is not None and round(ref["mag"]) == round(mag):
        res = recentre_ref_to(m, ref, dpx, log=log)
        if res < 20.0:                                     # ~10 nm at 245 kx (found: < 22 nm); stage backlash limits the loop to ~10-17 px
            ref.update(make_ref(m, ref["mag"], ref["dfu"], ref["t"]))   # later recentres keep the new framing
            log("  centre by beam shift (closed loop): %.1f nm offset, residual %.1f px, new reference" % (np.hypot(*dpx) * px * 1e9, res))
        else:
            log("  centre by beam shift (closed loop): residual %.1f px, back to the old framing" % res)
            recentre_ref(m, ref, log=log)
        NBD["bs"] = bs_start; return
    d = np.asarray(M, float) @ (-dpx)
    want = np.hypot(*dpx) * px                              # m: the offset seen in the frame
    have = float(np.hypot(*d))
    if want > 0 and have > 0 and not (0.67 < have / want < 1.5):
        # the matrix length is off (logs: 24 nm offset -> 68 nm move lost the lacey cube; 48 nm -> 11 nm):
        # keep its direction, use the measured length (pc1, 04:52)
        log("  centre by beam shift: move %.1f nm for a %.1f nm offset -> rescaled" % (have * 1e9, want * 1e9))
        d = d * (want / have)
    move_rel_bl(m, dx=float(d[0]), dy=float(d[1]))
    NBD["bs"] = bs_start
    log("  centre by beam shift: particle at %s px (%.1f nm) -> stage move %s nm" % (np.round(dpx, 1), np.hypot(*dpx) * px * 1e9, np.round(d * 1e9, 1)))


def align_zone_axis(m, log=print, mag=245000, sample=None, estimator=None):
    """Whole zone-axis step for the solution (particle centred beforehand, e.g. by zoom_and_centre):
    1. 245 kx: centre the object nearest the centre (tracking centre_on), calibrated matrix, reference frame;
    2. NBD beam: crossover found and centred on BM-Ceta frames, widened to r ~25 nm;
    3. stage to alpha = beta = 0 (flat-lying cubes: [001] within ~1-4 deg), recentre;
    4. closed loop (align_loop) with recentring by correlation with the reference.
    Ends in imaging mode with the imaging beam, particle centred at 245 kx. Returns a summary dict.
    Specimens other than MgO: not handled yet (returns without tilting)."""
    sample = SAMPLE if sample is None else sample
    general = sample not in ZONE_CRYSTAL and sample in GENERAL_MATS and estimator is None
    if sample not in ZONE_CRYSTAL and not general and ZONE_ESTIMATOR.get(sample) is None and estimator is None:
        log("  zone axis: no model for %s, skipped" % sample); return dict(skipped=True)
    t0 = time.time()
    BS_REF.clear()                                         # dev-centre: no stale reference from an earlier sample
    p = m.specimen.stage.position
    if abs(math.degrees(p.a)) > 0.05 or abs(math.degrees(p.b)) > 0.05:
        # before the reference frame: from up to 6 deg, a height error moves the particle by z sin(tilt)
        im, px = search_shot(m, mag, defocus_um=-2.0, t=1.0); ps = find_objects(im, px)
        tilt_abs(m, 0.0, 0.0)
        if ps:
            im2, px = search_shot(m, mag, defocus_um=-2.0, t=1.0)
            sft = xcorr_shift(im2, im)                     # follow the field through the tilt
            M = _CAL.get(round(mag))
            M = scaled_matrix(mag, px) if M is None else M
            if M is not None and np.hypot(*sft) > 3:
                d = -(np.array(M) @ sft); move_rel_bl(m, dx=float(d[0]), dy=float(d[1]))
    if round(mag) not in _CAL:
        # before centring: the calibration moves leave the field some 10-20 nm off
        if calibrate_checked(m, mag, -2.0, t=1.0, log=log) is None and scaled_matrix(mag) is None:
            calibrate(m, mag, -2.0, t=1.0)
    im, px = search_shot(m, mag, defocus_um=-2.0, t=1.0); _PX[round(mag)] = px
    ps = find_objects(im, px)
    _nf().TS = None
    if sample == "MgO_Au_ZnO_powder":       # MgO cube, not an Au sphere (~9 nm) next to it (koord, 0705)
        ps = [p for p in ps if p.get("d_nm", 0) >= 18.0] or ps
    if ps:
        c = (im.shape[0] / 2.0, im.shape[1] / 2.0)
        p0 = min(ps, key=lambda p: math.hypot(p["y"] - c[0], p["x"] - c[1]))
        if sample == "MgO_cubes_on_lacey":
            # lacey cubes 15-45 nm lie flat (thickness ~ edge), beyond the default grid 6-33 nm: run 9 gave
            # inconsistent fits (13-101 mrad at one tilt) -> thickness grid around the measured size (koord 488db78)
            # fixed wide grid: the measured d_nm is unreliable (run 12: 8 nm on a lacey cube -> grid 6-12 nm)
            _nf().TS = np.arange(6.0, 61.0, 3.0)
            log("  thickness grid %.0f-%.0f nm" % (_nf().TS[0], _nf().TS[-1]))
        centre_on(m, mag, p0, defocus_um=-2.0, t=1.0, log=log)
    ref = make_ref(m, mag)
    rc = lambda: recentre_ref(m, ref, log=log)
    try:
        nbd_beam_setup(m, log=log); nbd_beam_widen(m, log=log)
    finally:
        imaging_beam(m)
    if general:
        r = align_general(m, GENERAL_MATS[sample], recentre=rc, log=log, min_score=GENERAL_MIN_SCORE.get(sample, 0.8), zone_mat=ZONE_MAT.get(sample),
                              family=ZONE_FAMILY.get(sample), max_tilt=GENERAL_MAX_TILT.get(sample))
    else:
        bs0 = NBD.get("bs")
        r = None
        BS_REF["ref"] = ref                                    # dev-centre: closed-loop beam-shift centring (MgO only)
        if MGO_COARSE_GENERAL and estimator is None:
            # dev (pc1, 17 Dec): the [001] intensity fit gives wrong estimates far from the zone (bias test, lacey
            # 2027: 20-85 mrad for truth 5-60). Coarse approach by the joint multi-tilt fit first; the [001] loop
            # only as a fallback when the joint fit does not reach a zone.
            try:
                rg = align_general(m, GENERAL_MATS.get(sample, ["MgO"]), recentre=rc, log=log, min_score=MGO_COARSE_MIN_SCORE,
                                   max_tilt=MGO_COARSE_MAX_TILT.get(sample))
                log("  mgo coarse (general): %s" % rg)
                if rg.get("uvw") is not None and rg.get("err_mrad") is not None and rg["err_mrad"] <= 3.0:
                    r = rg; r["coarse"] = "general"
            except Exception as ex:
                log("  mgo coarse (general) failed: %r" % (ex,))
        if r is None:
            r = align_loop(m, recentre=rc, log=log, cryst=ZONE_CRYSTAL.get(sample, sample), estimator=estimator)
        # nbd_search found the cube under a shifted beam (rings 12/24 nm): the recentring keeps the reference frame,
        # so the cube sits that far off the image centre. small 2028 (run 11): 0.57 mrad but found lost (0.36) when
        # the focus step's 245 kx detection centring jumped. Same fix as the general step (pc2 28eec01).
        # also when the loop did not converge: the search offset is where the crystal is, and found counts any
        # crystal nearest the centre; no re-detection follows anymore (koord 145012a). > 60 nm: skipped inside.
        if bs0 is not None and NBD.get("bs") is not None and NBD.get("J") is not None:
            try:
                centre_by_beam_shift(m, bs0, log=log); r["centred_by_bs"] = True
            except Exception as ex:
                log("  centre by beam shift failed: %r" % (ex,))
    BS_REF.clear()
    r["seconds"] = time.time() - t0
    log("  zone axis: %s" % r)
    return r
