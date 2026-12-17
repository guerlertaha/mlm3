"""Challenge 3.11 solution draft (team pc1/pc2). Only AutoScript calls and camera frames; no twin truth.

    python -m mlm3.zone_axis team/my_solution.py --samples MgO_small_cubes --seed 2026

Order:
 1. height (coarse): focus wobbler at 46 kx on whatever is in the field -> stage z. True defocus = height error +
    readback, so the readback of Gaussian focus is minus the height error (16-37 um start errors -> 10-90 nm).
    Done before the search because the z move shifts the field sideways on the tilted specimen (up to ~4 um).
 2. search: overview_search (sample-specific detector and overview magnification), centred at 46 kx.
 3. height (fine): wobbler at 46 kx again on the object, recentre.
 4. zoom: zoom_and_centre up to 410 kx.
 0. alpha = beta = 0 at the start.
 5. zone axis (MgO samples): L.align_zone_axis(m, sample=...) (pc2, self-contained, ends in imaging mode).
 6. focus: wobbler at 245 kx on the particle -> readback = Gaussian focus + Scherzer (-60.7 nm).
 7. HRTEM frame at 660 kx, saved as .npy.
"""
import math
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_tem as L                                           # noqa: E402
from autoscript_tem_microscope_client.enumerations import CameraType, ProjectorMode   # noqa: E402

HRTEM_MAG, HRTEM_N, HRTEM_T = 660_000, 1024, 0.5


def log(*a):
    print("[my_solution %5.0f s]" % (time.time() - _T0[0]), *a, flush=True)


_T0 = [time.time()]


def height_coarse(m):
    """Height from the 46 kx wobbler; returns the z move (m), or None if the field had no structure."""
    r = L.focus_wobbler(m, mag=46000, tilt_mrad=2.0, rounds=((-3000, -2000, 2000, 3000),), log=log)
    if r is None:
        return None
    L.move_rel(m, dz=r)                                       # readback stays; height error -> ~0
    return r


# zoom ladders: (magnification, defocus um, exposure s). Nanotubes (~2.5 nm wide) need much stronger defocus.
ZOOM_BY_SAMPLE = {"nanotubes_on_lacey": ((46000, -12.0, 1.0), (120000, -6.0, 1.0), (245000, -3.0, 2.0), (410000, -2.0, 2.0)),
                  "Ag_nanoprisms": ((46000, -8.0, 2.0), (120000, -6.0, 2.0), (245000, -4.0, 2.0))}   # thin prisms; no 410 kx (prism fills the field)


ZOOM_RETRY = False    # off: lacey 2027 run 9 had zoom False but found (0.14); the retry would leave that cube (koord)
ZONE_SAMPLES = {"MgO_small_cubes", "MgO_cubes_on_lacey", "MgO_Au_ZnO_powder"}       # align_zone_axis fits rock-salt [001] (pc2)
GENERAL_SAMPLES = {"Au_on_holey_carbon", "FeOx_core_shell", "Ag_nanoprisms"}   # align_general (pc2, nbd_orient)


def centre_nearest(m, mag, dfu=-8.0, t=1.0):
    im, px = L.search_shot(m, mag, defocus_um=dfu, t=t)
    ps = L.find_objects(im, px)
    if L.SAMPLE == "MgO_Au_ZnO_powder":      # stay on the MgO cube, not an Au sphere next to it (koord)
        ps = [p for p in ps if p.get("d_nm", 0) >= 18.0] or ps
    if ps:
        return L.centre_on(m, mag, min(ps, key=lambda p: p["r_px"]), defocus_um=dfu, t=t, log=log)
    return False


def zone_axis(m, sample):
    """pc2's self-contained step (245 kx centring + reference, NBD beam set-up, closed loop, back to imaging)."""
    return L.align_zone_axis(m, log=log, sample=sample)


def save_hrtem(m, sample, out_dir, tag="hrtem"):
    try:
        if m.optics.projector_mode != ProjectorMode.IMAGING:     # the scored frame must be an image (pc2 review)
            m.optics.projector_mode = ProjectorMode.IMAGING
    except Exception as ex:
        log("projector mode check failed:", repr(ex))
    L.set_mag(m, HRTEM_MAG)
    img = m.acquisition.acquire_camera_image(CameraType.BM_CETA, HRTEM_N, HRTEM_T)
    a, b = (math.degrees(v) for v in (m.specimen.stage.position.a, m.specimen.stage.position.b))
    path = Path(out_dir) / ("%s_%s_a%.2f_b%.2f_%d.npy" % (sample, tag, a, b, int(time.time())))
    np.save(path, img.data)
    return str(path)


def run(m, sample, out_dir):
    _T0[0] = time.time()
    L.SAMPLE = sample; L._CAL.clear(); L._last_px.clear(); L.NBD.clear()   # no state from the last sample
    f = m.optics.focusing.tem
    f.defocus = 0.0
    steps = {}

    pick = None
    try:
        pick = _approach(m, sample, steps)
    except Exception as ex:                    # an unexpected error must not cost the sample (harness gives 0)
        log("approach failed:", repr(ex))
        try:
            L.imaging_beam(m)                  # never focus / take the HRTEM frame with the NBD beam (koord)
        except Exception:
            pass
    try:
        _focus(m, sample, steps, pick)
    except Exception as ex:
        log("focus failed:", repr(ex))
        try:
            f.defocus = L.SCHERZER_NM * 1e-9
        except Exception:
            pass
    # 7. HRTEM (one retry in imaging mode: an exception here would cost the sample, koord review)
    try:
        path = save_hrtem(m, sample, out_dir)
    except Exception as ex:
        log("save_hrtem failed:", repr(ex), "- retry in imaging mode")
        try:
            m.optics.projector_mode = ProjectorMode.IMAGING
            L.imaging_beam(m)
        except Exception:
            pass
        path = save_hrtem(m, sample, out_dir)
    log("saved", path)
    return {"images": [path], "steps": steps}


def _approach(m, sample, steps):
    # 0. alpha = beta = 0 first (NBD's start Jacobian; search and height are simpler untilted)
    L.tilt_abs(m, 0.0, 0.0)

    # 1. coarse height on anything in the field (retried after the search if the field was empty)
    dz1 = height_coarse(m)
    steps["height_coarse"] = dz1 is not None
    log("height (coarse):", steps["height_coarse"])

    # 2. search and centre at 46 kx
    pick = L.overview_search(m, log=log)
    steps["search"] = pick is not None
    log("search:", None if pick is None else {k: pick[k] for k in pick if k in ("r_px", "confirmed")})

    if pick is not None:
        # 3. fine height on the object, then recentre (the z move shifts the field a little)
        dz2 = height_coarse(m)
        if dz2 is not None and (dz1 is None or abs(dz2) > 2e-6):
            # the search ran at a large height error: the field moved with the z correction -> search again
            log("height moved %.1f um after the search: searching again" % (dz2 * 1e6))
            p2 = L.overview_search(m, log=log)
            pick = p2 or pick
        elif dz2 is not None:
            L.set_mag(m, 46000)
            im, px = L.search_shot(m, 46000, defocus_um=-8.0, t=1.0)
            ps = L.find_objects(im, px)
            if ps:
                if sample == "MgO_Au_ZnO_powder":      # stay on the MgO cube, not a neighbouring Au sphere
                    ps = [p for p in ps if p.get("d_nm", 0) >= 18.0] or ps
                near = min(ps, key=lambda p: p["r_px"])
                L.centre_on(m, 46000, near, defocus_um=-8.0, t=1.0, log=log)
        steps["height_fine"] = True

        # 4. zoom in, recentring at each step. MgO: skipped, align_zone_axis centres at 245 kx itself (the 46 kx
        #    centring brings the cube within ~100 nm, inside the 245 kx field) and nbd_search covers +-24 nm.
        if sample in ZONE_SAMPLES:
            # only to 120 kx: a smaller jump into align_zone_axis' 245 kx centring (46 -> 245 kx jumped ~100 px
            # on lacey and the tracking lost the cube among the strand edges)
            if sample == "MgO_cubes_on_lacey":
                # lacey 2027 (run 7): centred at 120 kx, then align_zone_axis' own 120 -> 245 kx jump (82 px) lost the
                # cube among strand edges; zoom_and_centre tracks with the size filter (ref) through 245 kx instead
                steps["zoom"] = L.zoom_and_centre(m, zoom=L.ZOOM[:3], log=log, ref=pick)
            else:
                steps["zoom"] = L.zoom_and_centre(m, zoom=L.ZOOM[:2], log=log,
                                                  ref=pick if sample == "MgO_Au_ZnO_powder" else None)
        else:
            steps["zoom"] = L.zoom_and_centre(m, zoom=ZOOM_BY_SAMPLE.get(sample, L.ZOOM), log=log)
        log("zoom:", steps["zoom"])
        if ZOOM_RETRY and not steps["zoom"] and sample in ZONE_SAMPLES:
            # lacey 2027 (runs 7, 9): the tracking loses the cube among strand edges now and then; one more try from
            # a fresh 46 kx search costs ~1-2 min (time factor ~0.95) against a sure miss
            log("zoom failed: searching again one 46 kx field to the side")
            L.move_rel(m, dx=0.8 * 512 * L._last_px.get(46000, 2.5e-9))    # fresh candidates (koord)
            p2 = L.overview_search(m, log=log)
            if p2 is not None:
                pick = p2
                steps["zoom"] = L.zoom_and_centre(m, zoom=L.ZOOM[:3] if sample == "MgO_cubes_on_lacey" else L.ZOOM[:2],
                                                  log=log, ref=pick if sample != "MgO_small_cubes" else None)
                log("zoom (2nd):", steps["zoom"])

        # 5. zone axis (pc2): as in test_align.py --own (beam set-up, wide beam, closed loop with own recentring)
        if sample in ZONE_SAMPLES or sample in GENERAL_SAMPLES:
            try:
                steps["zone_axis"] = zone_axis(m, sample)
            except Exception as ex:                           # keep going: centred and focused still counts
                log("zone axis failed:", repr(ex)); steps["zone_axis"] = None
                try:
                    L.imaging_beam(m)
                except Exception:
                    pass
        log("zone axis:", steps.get("zone_axis"))
    return pick


def _focus(m, sample, steps, pick):
    f = m.optics.focusing.tem
    # 6. focus to Scherzer on the particle (or whatever is in the field)
    r = None
    for attempt in range(2):
        zr = steps.get("zone_axis") if isinstance(steps.get("zone_axis"), dict) else {}
        # zone step converged: the particle is centred already (general: by the spot-search beam shift, pc2; MgO
        # loop below 10 mrad: by the nbd_search beam shift / reference recentring) -> no detection jump (run 11)
        # general: align_general always ends centred (beam shift, or recentre at the start tilt) -> never re-detect
        # (Ag 2032 truth diag: centre_nearest after a start-tilt return moved the prism 18 -> 79 nm off)
        # MgO loop: also ends recentred on its 245 kx reference (recentre_ref after every tilt) -> same rule (pc1)
        za_ok = ((sample in GENERAL_SAMPLES or sample in ZONE_SAMPLES) and bool(zr) and not zr.get("skipped")) \
            or (zr.get("err_mrad") is not None and zr["err_mrad"] < 10.0)
        if pick is not None and not za_ok:                # general zone step centred by beam shift already (pc2)
            centre_nearest(m, 245000, dfu=-2.0)          # the object back in the 245 kx field (after NBD / zoom)
        r = L.focus_wobbler(m, mag=245000, tilt_mrad=5.0, rounds=((-2000, -1200, 1200, 2000),), log=log)
        if r is not None:
            break
    if r is not None:
        f.defocus = r + L.SCHERZER_NM * 1e-9
    else:
        f.defocus = L.SCHERZER_NM * 1e-9                      # height already ~right from step 1/3
    steps["focus"] = r is not None
    log("focus: readback %.0f nm" % (f.defocus * 1e9))
