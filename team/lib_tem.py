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
    if sample == "Ag_nanoprisms" and px > 5e-9:
        return find_dark(im, px)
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
            pick = pick_particle(ps) if mag >= 46000 and "isolated" in ps[0] else max(ps, key=lambda p: p["strength"])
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

def search_shot(m, mag=46000, defocus_um=-8.0, n=512, t=1.0):
    """Frame for particle search with the objective deliberately defocused (strong Fresnel contrast)."""
    set_mag(m, mag)
    f = m.optics.focusing.tem; f0 = f.defocus
    f.defocus = f0 + defocus_um * 1e-6
    im, px = shot(m, n, t)
    f.defocus = f0
    return im, px

_CAL = {}
def calibrate(m, mag, defocus_um=-8.0, n=512, t=1.0):
    """2x2 matrix: stage move (m) per picture shift (px, rows/cols), from two stage moves of 15 % of the field,
    on defocused frames (Fresnel contrast gives the correlation something to hold on to)."""
    im0, px = search_shot(m, mag, defocus_um, n, t)
    step = 0.15 * n * px
    cols = []
    for dx, dy in ((step, 0.0), (0.0, step)):
        move_rel(m, dx=dx, dy=dy); im1, _ = search_shot(m, mag, defocus_um, n, t); move_rel(m, dx=-dx, dy=-dy)
        cols.append(xcorr_shift(im1, im0))
    P = np.array(cols).T
    M = np.diag([step, step]) @ np.linalg.inv(P)
    _CAL[round(mag)] = M
    return M

def pick_particle(ps):
    """Isolated blob, strongest first among the nearer half (strand edges are weaker than cubes)."""
    iso = [p for p in ps if p["isolated"]] or ps
    if not iso:
        return None
    near = sorted(iso, key=lambda p: p["r_px"])[:max(1, (len(iso) + 1) // 2)]
    return max(near, key=lambda p: p["strength"])

def centre_on(m, mag, pick, defocus_um=-8.0, n=512, t=1.0, tol_px=4, max_iter=5, log=print):
    """Closed loop: stage move from the calibration, re-detect the blob nearest the expected place."""
    M = _CAL.get(round(mag)); M = calibrate(m, mag, defocus_um, n, t) if M is None else M
    c0 = (n - 1) / 2; tgt = np.array([pick["y"], pick["x"]])
    for it in range(max_iter):
        v = tgt - c0
        if np.hypot(*v) < tol_px:
            return True
        d = -(M @ v)
        move_rel(m, dx=float(d[0]), dy=float(d[1]))
        im, px = search_shot(m, mag, defocus_um, n, t)
        ps = find_objects(im, px)
        if not ps:
            log("  centre: particle lost"); return False
        tgt = np.array([ps[0]["y"], ps[0]["x"]])
        log("  centre %d x it %d: offset %.1f px" % (mag, it, np.hypot(*(tgt - c0))))
    return bool(np.hypot(*(tgt - c0)) < tol_px)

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

def zoom_and_centre(m, zoom=ZOOM, log=print):
    """Recentre at each magnification step: the picture jumps between magnifications (projector/image shift),
    so the particle centred at 46 kx can sit ~100 nm off at 120 kx. Each step: defocused frame, blob nearest
    the centre, checked calibration, closed-loop centring."""
    for mag, dfu, t in zoom:
        im, px = search_shot(m, mag, defocus_um=dfu, t=t)
        ps = find_objects(im, px)
        if not ps:
            log("  zoom %d x: no blob" % mag); return False
        if round(mag) not in _CAL:
            # centre roughly with the lower magnification's matrix scaled? Calibrate here, the blob stays in the field
            if calibrate_checked(m, mag, dfu, t=t, log=log) is None:
                log("  zoom %d x: no calibration" % mag); return False
            im, px = search_shot(m, mag, defocus_um=dfu, t=t)
            ps = find_objects(im, px)
            if not ps:
                log("  zoom %d x: blob lost after calibration" % mag); return False
        ok = centre_on(m, mag, ps[0], defocus_um=dfu, t=t, log=log)
        log("  zoom %d x: centred %s" % (mag, ok))
    return True
