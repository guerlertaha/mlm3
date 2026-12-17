# Challenge 3.11 — automated zone-axis alignment: our solution

Entry point: `team/my_solution.py` (`run(microscope, sample, out_dir)`). It needs `lib_tem.py`, `nbd_fit.py` and
`nbd_orient.py` in the same folder. Dependencies: numpy, scipy, scikit-image (nanotube detector only) and the
AutoScript client. The solution uses only AutoScript calls and camera frames. It reads no twin ground truth: we
used truth only in development scripts (`diag_track.py`, `test_*`, `collect_*`), which the solution does not import.

## Rules we kept
- Only AutoScript calls and camera frames. No `twin.*` configuration reads, no `twin.mtruth` / `twin.metrics`, no
  `multiscale` truth. A grep of the four solution files finds `twin.` only in one comment (`lib_tem.py`, origin of
  `SCHERZER_NM`).
- Lattices, structure factors (Molière f(s)) and zone tables are hand-coded in `nbd_orient.py` and `nbd_fit.py`.
- Calibration constants come from practice seeds: `SCHERZER_NM = −60.7` (300 kV and Cs) and the start tilt Jacobian
  `J_TILT0`.

## Installation
1. Clone this repository, [MLM3_Challenges](https://github.com/christophys/MLM3_Challenges) and EDMORE (main,
   17 Dec or later) side by side: `../MLM3_Challenges`, `../EDMORE`.
2. Install, with the AutoScript wheels from EDMORE (they are not on PyPI):
   ```sh
   pip install -r MLM3_Challenges/requirements.txt
   pip install --find-links EDMORE/vendor/talos-twin/wheels -r <this repo>/requirements.txt
   ```
   Pinned: numpy 2.4.6, scipy 1.17.1, scikit-image 0.26.0, autoscript-core 1.3.0,
   autoscript_tem_microscope_client 1.17.0, thermoscientific_logging 1.3.0.
3. Start the TEM twin on port 7524, from `EDMORE/vendor/talos-twin`: `python -m tem_twin3 --headless`.
4. Run from the MLM3_Challenges root, so that `mlm3` imports. The four `.py` files must stay in one folder;
   `my_solution.py` adds that folder to `sys.path`.

```sh
cd MLM3_Challenges
python -m mlm3.zone_axis ../<this repo>/team/my_solution.py --seed 2026                     # all 8 specimens
python -m mlm3.zone_axis ../<this repo>/team/my_solution.py --samples MgO_small_cubes --seed 2028
```

## Hardware and time per seed
- pc1: Windows 11, AMD Ryzen 7 4700U (8 cores), 24 GB RAM, Python 3.11.6, twin `lod=auto`.
- pc2: macOS 26.5, Apple M1, 8 GB RAM, Python 3.11.15, twin headless.
- Wall time per specimen (development runs): Au 170–200 s, FeOx 180–320 s, Ag 330–610 s, MgO 600–800 s,
  needles / nanotubes 150–300 s.
- **One seed (all 8 specimens in sequence) takes about 60–75 min** on either machine. The final run gives the exact
  sum (see Results). The score divides by (1 + t / 1800 s) per specimen.

## Pipeline (per specimen)

| step | what | how |
|---|---|---|
| 0 | start | α = β = 0, defocus readback 0 |
| 1 | coarse height | Focus wobbler at 46 kx: image shift between beam tilts ±t, sub-pixel correlation, median over several defocus offsets. Rejected if the spread is > 150 nm. True defocus = height error + readback, so the measured Gaussian-focus readback gives the z move (start errors 16–70 µm → < 0.1 µm). |
| 2 | search | Detector for each specimen: Hessian blobs (cubes, spheres), dark-mass spots (`find_dark`, Ag prisms), ridge segments (needles), a tube detector (nanotubes). Square-spiral tiling when the field is empty; the candidate is confirmed at 46 kx. Powder: largest compact blob (`pick_big`, the MgO cube rather than Au spheres). |
| 3 | fine height | Wobbler again, on the object, then recentre. |
| 4 | zoom | Recentre at each step. Default ladder 46 → 120 → 245 → 410 kx (Au, FeOx, needles, nanotubes); MgO samples stop at 120 kx (lacey 245 kx), because the zone step centres at 245 kx itself; Ag stops at 245 kx. The step uses defocused frames, checked stage calibration, closed-loop centring and a size filter against the previous step. |
| 5 | zone axis | Nano-beam diffraction (NBD); see below. Ends in imaging mode with the imaging beam. |
| 6 | focus | Wobbler at 245 kx on the particle → Gaussian focus + Scherzer (−60.7 nm at 300 kV). |
| 7 | HRTEM | 660 kx frame saved as `.npy`. Any exception in steps 0–6 is caught; an HRTEM frame is always written. |

### NBD set-up
- Spot-9 beam, condensed to its crossover and centred on the BM-Ceta through a magnification ladder (8.3 → 245 kx).
- Condenser stigmation runs at 8.3 kx. The beam is then widened to r ≈ 12–15 nm.
- Dose is measured on the first pattern; the camera length (590 / 460 mm) and the exposure are chosen to keep every
  frame below the damage and over-exposure limits.
- Result: camera factor 1.0 in all runs.

### Zone-axis estimators
- **MgO cubes** (`align_loop` + `est_mgo001`, small cubes / lacey / powder):
  - Closed loop on the [001] pattern. The lattice origin and in-plane angle come from Friedel pairs.
  - The tilt off the zone comes from a least-squares fit of the ZOLZ spot intensities (two-beam Pendellösung per
    reflection, with the thickness as a free parameter).
  - Broyden-updated tilt Jacobian, trust region.
  - After every tilt the particle is recentred by phase correlation with a reference frame. This uses no detection,
    so it cannot jump to a neighbouring object.
  - Beam-shift search (rings of 12 / 24 nm) when the pattern is poor.
- **Any crystal** (`align_general` + `nbd_orient`, Au / FeOx / Ag):
  - Patterns at the start tilt and at +1° in α and in β → joint orientation fit. The candidate lattices,
    structure factors (Molière f(s)) and Friedel-pair origin are hand-coded.
  - The nearest reachable zone with |u|,|v|,|w| ≤ 3 is approached directly from the stage angles, in steps of ≤ 4°
    with a refit after each step.
  - Safeguards: joint score < 0.8, no zone found, or a final error > 10 mrad → back to the start tilt.
  - FeOx: only hematite is fitted (the scored crystal is the core). Ag: only ⟨111⟩ zones within 6° of the start
    (flat prisms).
- **Particle at the centre after the zone step:**
  - The beam shift at which the search found the crystal is converted into a stage move (`centre_by_beam_shift`).
  - There is no detection-based re-centring after the zone step. On busy specimens it jumped to neighbours and lost
    "found" in several runs.

## Results (seeds 2026 + i, i = position in the specimen list)

_Final run 2026-12-17, 04:51–05:33, code at commit 1d4d4db (tag `final-1d4d4db`), logs in `team/results/final_<specimen>.log`, total from `python team/final_total.py team/results/final_*.log`. θ is to the zone nearest the object the scorer found nearest the centre, so it is shown even when "found" is no._

| specimen | seed | found | θ (mrad) | focus | time (s) | score |
|---|---|---|---|---|---|---|
| Au_on_holey_carbon | 2026 | yes | 23.7 | 0.94 | 291 | 0.000 |
| MgO_cubes_on_lacey | 2027 | no | 60.1 | 0.97 | 1070 | 0.000 |
| MgO_small_cubes | 2028 | no | 138.9 | 0.86 | 809 | 0.000 |
| FeOx_core_shell | 2029 | yes | 1.6 | 0.86 | 539 | 0.560 |
| nanotubes_on_lacey | 2030 | no | – | 0.75 | 80 | 0.000 |
| needles_on_holey | 2031 | no | – | 0.98 | 88 | 0.000 |
| Ag_nanoprisms | 2032 | no | – | 0.44 | 322 | 0.000 |
| MgO_Au_ZnO_powder | 2033 | no | 61.9 | 0.83 | 452 | 0.000 |

**Total (mean over the 8 specimens): 0.070.** No crash or exception in any run. Only FeOx scored (0.560).
- Au, small cubes: lost on the zone step (wrong joint-fit zone; ambiguous MgO fit).
- Lacey, powder, Ag, needles, nanotubes: lost earlier, in detection/tracking during the zoom.

Best single results during development, at these seeds:
- Au 0.715 (θ 0.8 mrad, 194 s).
- MgO_small_cubes 0.45 (θ 1.0 mrad).
- small cubes also reached θ 0.57 mrad, but "found" was lost by a final re-centring that has since been removed.

The twin is not deterministic across runs with the same seed (noise → a different object gets picked). A single run
is therefore a noisy estimate: Au gave 0.715 once and 0 (θ 30 mrad on another particle) once.

## Known weaknesses
- **Pixel-to-stage matrix length is unreliable.** The final centring moves the stage by the beam-shift offset through a
  calibration matrix (the 245 kx calibration is often rejected, then a scaled fallback is used) whose length was off by ×0.2–2.8 in logs (24 nm offset → 68 nm move lost a lacey cube). The last
  code change keeps the matrix direction and uses the measured length when the ratio leaves 0.67–1.5. It was not live-tested
  before the final run.
- **Tracking on lacey carbon:** strand edges look like cubes to the blob detector, so zoom centring sometimes follows
  an edge.
- **Thick crystals:** the MgO intensity fit is ambiguous for lacey cubes (25 ± 9 nm, beyond the original thickness
  grid of 6–33 nm). Lacey now uses a 6–60 nm grid, untested at the freeze.
- **[001] intensity fit: sign ambiguity v ↔ −v for tilts ≳ 30 mrad.**
  - Through the visible ZOLZ spots (|g| ≲ 7 nm⁻¹), the Laue circle is almost a straight line g·v ≈ 0, and that line is
    the same for v and −v.
  - Only the Ewald curvature term λg²/2 tells them apart: about 8 % of g·v for 200 at 60 mrad.
  - So a low-residual fit can return the mirrored tilt. The loop then steps the wrong way, sees "worse" and returns.
    The same seed converged to 0.57 mrad in one run and diverged in another.
  - Fix (not done): resolve the sign with a known stage step, keeping both hypotheses until the first step.
- **Sparse patterns on small particles** (Au, 8–16 nm): 3–7 spots per pattern give a joint score of 0 or a wrong
  fit. The frozen code takes two extra patterns (−1° α, −1° β) when the first fit is weak: Au 2026 went from
  θ 89 to 3.1 mrad in a live test.
- **Powder:** neighbouring Au spheres and ZnO rods disturb both the 245 kx centring and the MgO fit; only the MgO
  cubes have a zone estimator.
- **Ag prisms:** the patterns seem dominated by hBN / support. The fit gives a wrong orientation, finds no ⟨111⟩
  within 6°, and the prism stays at the start tilt (found kept, θ 30–60 mrad).
- **Final focus step:** the 245 kx wobbler and the defocus change can move the field by ~10 nm (Au diag: 9 → 19 →
  13 nm), against a tolerance of ±23 nm at 660 kx.
- **Needles / nanotubes:** the score needs the midpoint of a 0.15–1.5 µm object within ±23 nm at 660 kx, and there is
  no zone estimator for ZnO / graphite. Search and centring run (nanotubes: Hessian ridge + Hough line detector,
  25-tile spiral at 46 kx, −14 µm; needles: ridge segments at 8.3 kx), but they centre a segment, not the object
  midpoint, so "found" fails (planned: two-tip midpoint centring).
- **Laue-circle / Kikuchi estimate (tried, dropped):** on twin NBD patterns far from the zone the visible spots are
  mostly Friedel pairs g/−g rather than the Laue arc, so the tilt magnitude is not measurable. The pair normal gives
  the direction (MgO ~4° median error), but the sign is a coin flip. Kikuchi lines are too weak for 5–60 nm particles.
- **Wall time:** 200–800 s per specimen (time factor 0.7–0.9), dominated by the NBD beam set-up (~3 min).

## Next steps (with evidence from offline tests on recorded patterns)
- **Trust the MgO intensity fit only if the second minimum is clearly worse.** On 25 recorded small-cube patterns with
  known θ (9–92 mrad), `res2/res ≥ 1.5` marked 9 fits and 8 of them were right. Below 1.5, 8 of 16 were wrong, mostly at
  θ ≥ 45 mrad. The wrong minimum is usually not exactly −v (only 2 of 25), so "try −v" is not enough.
  - Choosing between the first and second minimum by consistency with neighbouring ±1° patterns did not help either
    (12/25 right, same as the default). In 8 of the 16 ambiguous fits both minima were wrong: above ≈ 40 mrad the
    intensity model does not fix the size of the tilt, not only its direction.
  - Plan: coarse approach with a joint multi-tilt fit (as `align_general`), then the [001] intensity loop near the zone.
  - A thickness grid of 6–60 nm instead of 6–33 nm costs no accuracy on thin cubes.
- **Joint-fit score is not a measure of correctness.** `score_R` only checks predicted positions and does not penalise
  unexplained spots. 13 of 30 offline Au fits scored ≥ 0.9 with errors > 10 mrad, and hBN scored 0.976 on pure Ag
  data. The fix is a metric with both precision and recall. In the final Au run the fit converged on [0 3 −2] with
  score 0.985 from patterns with only 2–3 spots; the true nearest zone was 23.7 mrad away. Higher-index zones should
  need more spots. Five patterns never hurt and helped twice (kept).
- **Shorten the NBD set-up.** It takes 2.5–5 min on small cubes and 4.5–9 min on lacey (condenser stigmation, centring
  at 8.3 kx). Halving it gives lacey about +8 % relative through the time factor.
- **Ag prisms: zone prior together with origin ranking.** A live test that limited the joint fit to ⟨111⟩ zones
  converged with score 0.92–0.97 on a zone 79 mrad from the truth, because the pattern origin (Friedel centre) was
  wrong by 288 px. A zone prior only helps if origin candidates with a small offset are tried first (not kept).
- **Midpoint centring for elongated objects** (needles, nanotubes): find both tips at 46 kx, centre each at 410 kx,
  move to the mean of the two stage positions.
