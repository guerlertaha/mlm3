# MgO_small_cubes seed 3000, MGO_COARSE=1: analysis (offline only)

## 1. How the scorer works (MLM3_Challenges/mlm3/zone_axis.py)
- `object_at_centre` (l.146-172): takes one fresh BM-Ceta frame at the last magnification, then picks the crystal **nearest that frame's centre** from the truth inside that field. `dist` is distance divided by the **full field width**.
- `found = dist <= 0.25` (l.196). The misorientation is measured on that same nearest object (l.197), not on the particle the solution aligned on. They can be different particles.
- Score `= float(found and imgs) * orient * ...` (l.200). So found=false gives 0 whatever the misorientation.
- [100] and [00-1] are the same zone family for cubic MgO. The scorer reports the nearest of all |uvw|<=3 directions (l.127-143), so the label difference means nothing.
- The tilt conventions match: `nbd_orient.stage_rot` equals `fl.stage_rotation` exactly (checked numerically). The degree/mrad numbers in the log are consistent, e.g. (-0.99,4.89) to (-1.85,6.78) is 2.08 deg = 36.3 mrad.

## 2. What err_mrad 0.175 means
- It is **not a fit residual**. `align_general` (lib_tem.py l.1462-1466) recomputes `zone_tilt(stage_rot(ab) @ Rs, zone)` with the same fitted `Rs` that chose `ab`. After the last step it is about 0 by construction, so it validates nothing.
- The real quality measure is the joint score: 0.873, just above `min_score` 0.8. Per-pattern scores were [0.94 0.86 0.81].
- The fit was built on sparse patterns: 5/5/7/4 spots, two of them dropped. The lattice-origin offset `off [129.1 -123.7]` px was fixed from the first three sparse patterns and never re-estimated (`fit.off`, l.1363), so it may be wrong.
- At the claimed zone the pattern had **0 spots**. A spot search then found 4. A real MgO zone pattern would be rich.
- **Truth check** (offline `ms.build`, the same truth the scorer uses):
  - The scored particle is id 403486300 (14.9 nm), with misorientation exactly 87.394 mrad.
  - Its true [001] is about 36 mrad from (0,0). It is reached at about (alpha -0.6, beta +2.0) deg.
  - Its neighbour 43 nm away (11.5 nm) is 24 mrad off.
  - None of the 51 particles near the start is within 3 mrad of a zone at (-1.854, 6.781).
  - At zero tilt the misorientations are 5.5-92 mrad, median 38. The fitted target was 7.03 deg = 123 mrad away, which is outside that range.
- So the fit **locked onto a wrong orientation and reported a tiny err**.

## 3. Why the particle ended off-centre (0.555)
- The particle was never centred in the first place:
  - Centring at 46 kx failed ("object not found", log lines at 60-118 s).
  - At 245 kx the centring diverged: 7.6, 15.4, 22.2, 37.5 px.
- The eucentric error was 48 nm, so the tilt walk was only 48 nm x sin(7 deg) ≈ 6 nm. That is not the cause.
- Re-centring does run after each tilt (`take()` calls `recentre_ref`), and once more by beam shift at the end (10 nm offset, stage move [13.4 -5.7] nm). No detection runs after the focus step.
- 0.555 of a field is about 130-150 nm at 245 kx (0.55 nm/px x 512). The frame centre was on support, not near the cube.
- coarse0 on the same seed also ended with no crystal in the frame (`centre_offset_fraction` null).
- Seed 3000 is therefore a **search/centring failure in both variants**. This A/B cannot separate them. The twin is also not deterministic here: the height step gave True in coarse0 and False in coarse1.

## 4. Fixes (not applied), ranked
1. **Tilt gate for flat cubes** (one line, highest value, no risk). Truth says [001] is within about 5.3 deg of zero tilt. Both fits here (8.35 deg and 7.03 deg) would have been rejected, and `align_general` would return uvw None, so it falls back to `align_loop`:
   ```diff
   -GENERAL_MAX_TILT = {"Ag_nanoprisms": 6.0}
   +GENERAL_MAX_TILT = {"Ag_nanoprisms": 6.0, "MgO_small_cubes": 5.5, "MgO_cubes_on_lacey": 5.5, "MgO_Au_ZnO_powder": 5.5}
   ```
   and pass it in the MgO call (l.1571): `..., min_score=0.8, max_tilt=GENERAL_MAX_TILT.get(sample))`.
2. **Stricter acceptance** at l.1573: require `rg["score"] >= 0.9` (this run had 0.873) as well as `err_mrad <= 3`.
3. **Spot-count sanity check**: reject when the last pattern at the target has fewer than about 8 spots, or needed a spot search.
4. The real bottleneck is centring at 46 kx / 245 kx. In main's final runs all three MgO samples had found=false (0.25, 0.46, 0.61). This is too big a change for tonight.

## Verdict
- The score is 0 without orientation credit (`orient = 0` beyond 10 mrad), and main already scores 0 on MgO because found=false.
- Dev's coarse path is therefore **about neutral** for tonight. It is slightly positive if fix 1 is added, which stops the wrong 7 deg excursions.
- Without fix 1 there is a small downside: it can tilt a luckily near-zone particle (under 10 mrad) away. I would not expect it to gain anything on its own.
- Note: dev defaults to `MGO_COARSE="1"` (l.1266), so the path is on unless the env var is set to 0.
