# MgO centring loss: analysis (read-only, dev 6003624)

Field at 660 kx is 89.5 nm (mlm3/hrtem.py FIELD_NM), so found means the particle is within 22.4 nm of the centre. 245 kx search frames are 0.478 nm/px. `centre_offset_fraction: null` means no crystal at all in the 89.5 nm field.

## 1. Where the particle leaves the centre
- **small_cubes 3001 coarse0** (0.53 mrad, 0.396 = 35 nm). The 245 kx centre_on never converges: 35, 21, 24, 21 px, lost, then 10 px (l.157-177). The reference is taken with the cube about 5 nm off. nbd_search: good pattern at ring 12 nm #3, so the cube sits at (0,-25) px in the reference framing. That is 12 nm, which on its own would still count as found (0.13). The loss is at `centre by beam shift: move 1.1 nm for a 12.0 nm offset -> rescaled` and `stage move [10.7 -5.4] nm` (443 s). The matrix was off by a factor of 10 in length, so its direction is not reliable either. After that only the wobbler, the defocus change and the save run. The particle leaves at centre_by_beam_shift.
- **lacey 3000 coarse1** (0.42 mrad, offset null; not on your list, also lost). `move 41.7 nm for a 17.3 nm offset -> rescaled` and `stage move [16.7 4.8]` (600 s) leave no crystal in the frame.
- **small 3001 coarse1**. align_general's bs_centre moves 20 nm (494 s), then the align_loop fallback calls recentre_ref, which goes back to the *old* reference while NBD['bs'] was already reset. The beam loses the cube (`nbd search: no good pattern within 24 nm`), offset null. A second bug.
- **powder 3000 coarse1** (1.45 mrad, Au, 0.258 = 23.1 nm). There was no beam-shift search (no centre-by-bs line, db = 0). The 245 kx centring ended at 20.8 px, not converged (l.80-102). The Au sphere was simply at the edge of the r 16 nm beam. Nothing after alignment moved it. It lies 0.7 nm outside the limit.
- run11 (0.57 mrad, 0.356): the old focus-step centre_nearest jump (41-48 px, then "not found"). Already fixed by za_ok.

## 2. Common cause
- **Open-loop centre_by_beam_shift with a corrupted 245 kx matrix (main cause).** _CAL[245000] collects Broyden updates from centre_on (detection jitter) and from recentre_ref after every tilt. The move direction implied by the logs is 243, 187, 55, 256 and 181 deg in five runs. It is not a consistent rotation or reflection, so the direction is effectively random. The length rescale (04:52) hides this. A 12 nm offset can become anything from 0 to 24 nm, plus residuals.
- **The recentre reference is never updated after a bs centring** (bug 3 above).
- **Secondary, systematic:** the twin images VO + Δf·τ (twin_bridge._geometry, "image walks with focus"), with H.tau about 2-4.5 mrad. All references and centring use frames at -2 µm, and the final frame is at about -0.1 µm. That gives a fixed offset of roughly 2-9 nm per seed. This could explain powder c1 (and the README's "focus step moves ~10 nm").

## 3. Smallest change (diff, NOT applied; MgO branch only)
```diff
+BS_REF = {}      # align_zone_axis (MgO): reference for a closed-loop beam-shift centring
+def recentre_ref_to(m, ref, tgt, it=4, tol_px=2.0, log=print):
+    """recentre_ref with target: ref point tgt (rows, cols from centre) ends at the frame centre."""
+    mag, px = ref["mag"], ref["px"]
+    M = _CAL.get(round(mag)); M = scaled_matrix(mag, px) if M is None else M
+    sv = None if M is None else np.linalg.svd(np.asarray(M, float), compute_uv=False) / px
+    if sv is None or not (0.6 < sv.min() and sv.max() < 1.6 and sv.max() / sv.min() < 1.5):
+        log("  recentre to target: matrix off %s, calibrating" % (None if sv is None else np.round(sv, 2)))
+        M = calibrate(m, mag, ref["dfu"], t=ref["t"])
+    M = np.array(M, float); tgt = np.asarray(tgt, float); prev = None
+    for k in range(it):
+        im, _ = search_shot(m, mag, defocus_um=ref["dfu"], t=ref["t"])
+        sft = xcorr_shift(im, ref["im"])
+        if prev is not None and np.hypot(*(sft - prev[0])) > 3:
+            seen = sft - prev[0]; M = M + np.outer(prev[1] - M @ seen, seen) / float(seen @ seen)
+        e = sft + tgt
+        log("  recentre to target %s px: error %.1f px" % (np.round(tgt, 1), np.hypot(*e)))
+        if np.hypot(*e) < tol_px:
+            break
+        d = -(M @ e); lim = 0.15 * 512 * px
+        if np.hypot(*d) > lim: d *= lim / np.hypot(*d)
+        move_rel_bl(m, dx=float(d[0]), dy=float(d[1])); prev = (sft, d)
+    return float(np.hypot(*e))

 def centre_by_beam_shift(m, bs_start, mag=245000, log=print):
     ...
     if np.hypot(*dpx) * px > 60e-9: ... return
+    ref = BS_REF.get("ref")
+    if ref is not None and round(ref["mag"]) == round(mag):
+        res = recentre_ref_to(m, ref, dpx, log=log)
+        if res < 4.0:
+            ref.update(make_ref(m, ref["mag"], ref["dfu"], ref["t"]))   # later recentres keep the new framing
+        else:
+            recentre_ref(m, ref, log=log)                              # failed: back to the old framing
+        NBD["bs"] = bs_start; return
     d = np.asarray(M, float) @ (-dpx)
 ...
 # align_zone_axis, MgO branch (else:), before align_general / align_loop:
+        BS_REF["ref"] = ref
+        try:
             ...existing coarse + align_loop + centre_by_beam_shift...
+        finally:
+            BS_REF.clear()
```
`ref.update` changes the dict in place, so the `rc` lambda picks up the new reference. That fixes bug 3 too. General samples (FeOx found 0.13 with open-loop) are untouched.

**Expected effect:** small 3001c0: about 12 nm closed loop, then roughly 0-10 nm (τ walk) → found, score about 0.7. lacey 3000c1: 0.42 mrad, focus 0.70 → about 0.48. small 3001c1: the old reference is no longer restored; the score stays 0 (no zone fit). powder c1: no change (db = 0), still 0.258. Extra cost: 1-4 frames (about 5-15 s), plus about 20 s if it calibrates. Time factor about -1 %.

**Risks:**
- The xcorr locks onto the wrong peak in a low-contrast field. This is mitigated by the 4 px residual check and the fallback to the old reference. recentre_ref already relies on the same correlation all run.
- Calibrate moves ±37 nm and comes back.
- If the ring position was a neighbour cube, we centre the diffracting one. That is what the scorer wants.
- It does not change found=true MgO runs without a beam-shift search (db = 0: returns early as before).

Optional, not for tonight: the τ-walk correction. One extra frame at -4 µm, with s = xcorr(frame -4, frame -2), and target += s. Its sign and size are not checked against the twin.

## 4. Verdict
Worth one test tonight. It is about 25 lines, MgO only, and fixes an observed failure mode that cost 2 near-perfect alignments in the A/B. Test small_cubes 3001 coarse0 and lacey 3000 coarse1 (2 × 10 min), then one currently-found MgO run as a regression check. Do not expect it to rescue powder c1.
