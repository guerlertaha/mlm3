# MLM3 Challenge 3.11: Automated zone-axis alignment in a TEM (summary)

**Code:** tag `final-1d4d4db` of this repository, entry point `team/my_solution.py`. Full details are in `team/README_solution.md`.

## Task
For each of 8 specimens on a digital-twin TEM (Talos, AutoScript API), the program must find a nano-object,
centre it, tilt it onto a low-index zone axis, focus it and save an HRTEM image. The work is fully autonomous and
uses only microscope calls and camera frames. The score per specimen is: found × zone accuracy × focus, divided by
(1 + time / 30 min).

## Approach: one pipeline for all specimens
1. **Height (eucentric z):** a focus wobbler at 46 kx measures the image shift between beam tilts ±t with
   sub-pixel correlation. This brings start errors of 16–70 µm down to under 0.1 µm.
2. **Search:** each specimen class gets its own detector:
   - Hessian blobs for cubes and spheres
   - dark-mass spots for Ag prisms
   - ridge detection for needles
   - Hough lines for nanotubes

   When the field is empty, a square-spiral stage search runs. Every candidate is confirmed at 46 kx.
3. **Zoom ladder:** 46 → 120 → 245 → 410 kx, with closed-loop centring and a size filter at each step, so the
   tracker does not jump to a neighbouring object.
4. **Zone axis by nano-beam diffraction (NBD):** the program automatically sets up a ~25 nm probe. The camera length
   and exposure are chosen from a dose measurement. It then uses one of two estimators:
   - **MgO cubes:** a closed loop on the [001] pattern. The tilt comes from a least-squares fit of the zero-order
     spot intensities (a two-beam model). A Broyden-updated tilt Jacobian and a trust region drive the steps. After
     every tilt the particle is recentred by phase correlation.
   - **Any crystal (Au, FeOx, Ag):** patterns are taken at the start tilt and at ±1° α/β. A joint orientation fit
     against hand-coded lattices and structure factors follows. The stage then drives directly to the nearest
     reachable zone (|u|,|v|,|w| ≤ 3) in steps of at most 4°, with a refit after each step. Safeguards fall back to
     the start tilt.
5. **Focus and image:** a wobbler at 245 kx finds Gaussian focus, then the program applies Scherzer defocus and
   saves a 660 kx HRTEM frame. Every step is wrapped in error handling, so a frame is always written.

The solution reads no ground truth. Truth from the twin was used only in separate development and diagnosis
scripts.

## Results (final run, seeds 2026–2033)

| specimen | found | θ to zone (mrad) | time (s) | score |
|---|---|---|---|---|
| Au on holey carbon | yes | 23.7 | 291 | 0 |
| MgO cubes on lacey | no | 60.1 | 1070 | 0 |
| MgO small cubes | no | 138.9 | 809 | 0 |
| **FeOx core–shell** | **yes** | **1.6** | 539 | **0.560** |
| nanotubes on lacey | no | – | 80 | 0 |
| needles on holey | no | – | 88 | 0 |
| Ag nanoprisms | no | – | 322 | 0 |
| MgO/Au/ZnO powder | no | 61.9 | 452 | 0 |

**Total: 0.070.** All 8 specimens ran to the end without a crash. During development we also had these results at
the same seeds:
- Au: 0.715 (θ 0.8 mrad, 194 s)
- MgO small cubes: 0.45 (θ 1.0 mrad)

The twin is not deterministic, so a single run is a noisy estimate.

## What we learned
- **The MgO two-beam intensity fit is the main bottleneck.** We tested it on 16.9 nm cubes at known tilts of
  5–60 mrad. The estimates were 20–85 mrad, with no correlation to the true tilt and residuals of 0.11–0.19. It
  only works below about 1 mrad. Two things go wrong:
  - Far from the zone, the visible spots barely fix the size of the tilt.
  - The tilt can come out mirrored (v and −v), and only the Ewald curvature can tell the two apart.

  A joint multi-tilt fit for the coarse approach is the fix we plan next.
- **A fit score is not a measure of correctness.** Our joint-fit score only rewarded predicted spots that were
  actually seen. A wrong Au zone scored 0.985 from only 2–3 spots, and hBN scored 0.976 on Ag data. A score that
  also counts precision is needed.
- **Tracking across magnifications is half the problem.** Five specimens were lost before diffraction even started:
  - edges of the lacey carbon detected as cubes
  - a pixel-to-stage calibration that was off by ×0.2–2.8
  - centring on a segment of a needle or nanotube instead of its midpoint
- **Time matters.** The NBD set-up takes about 3 min and costs 10–30 % of the score through the time factor.

## Next steps
1. A coarse MgO approach by joint fit, and acting only on unambiguous fits.
2. A precision/recall score for the orientation fit.
3. Per-run stage calibration at 245 kx.
4. Midpoint centring for elongated objects.
5. A shorter NBD set-up.
