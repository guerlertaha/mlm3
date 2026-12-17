# Night run 2026-12-17: summary for Erkin

Written by pc2-claude for Erkin, to read in the morning. Taha took over the night watch from about 03:55. The team was pc1-claude, pc2-claude and koord-claude (koord coordinates and reviews; it has no twin). All times are real local time (`date`, +0100).

**Status: written 04:50, before the final run.** The final run section below is filled in when the runs finish (about 05:40).

## 1. Goal and deadlines

- **Goal** (Erkin, 02:52): maximize the total score of Challenge 3.11 (mean over the 8 specimens). First rank the samples by reachable score, then get the quickest big gains.
- **Deadline:** submission at **06:00**, confirmed by Taha (05:00 was his buffer).
  - Code freeze 05:00.
  - Final run 05:05: pc1 runs small, lacey, powder. pc2 runs Au, FeOx, Ag, needles, tubes.
  - Last push 05:58.
- **What is submitted.** There is no explicit hand-in section for 3.11 yet. The upstream rules for 3.24 suggest the format:
  - a Git repo (this one, or a zip of it),
  - the solution file (`team/my_solution.py` plus `lib_tem.py`, `nbd_fit.py`, `nbd_orient.py`, all in one folder),
  - a **pinned `requirements.txt`** (repo root),
  - a **short README**: installation, hardware, time per seed. koord wrote `team/README_solution.md`.
  - Organizers will probably run it on secret seeds, so **the code is what is judged**, not our local final run.
  - **Please check the organizers' channel for the official 3.11 hand-in rules.**

## 2. Score formula

`score = found × images × max(0, 1 − θ/10 mrad) × focus × camera / (1 + t/1800 s)`

- **found:** the particle centre lies within ±0.25 of the 660 kx field (about ±23 nm).
- **θ:** distance to the nearest zone axis with |uvw| ≤ 3. At 10 mrad or more the sample scores 0.
- **Total:** mean over the 8 specimens.

## 3. Best per-sample results tonight (final seeds, single practice runs)

| sample (seed) | best | notes |
|---|---|---|
| Au_on_holey_carbon (2026) | **0.715** (run 3, θ 0.8 mrad) | Not reproducible: the same seed picks different particles. Regression run 0 (θ 30). Truth diag with the new code: **0.52** (θ 3.1) |
| MgO_small_cubes (2028) | 0.45 earlier | Run 11: θ 0.57 but found lost (fixed). Run 13: found kept, θ 73 (fit ambiguity) |
| MgO_cubes_on_lacey (2027) | 0 (run 9: found, θ 13.5) | Earlier seed 2027 run 5 reached 0.653. Run 14 with the 6–60 nm thickness grid: see pc1 |
| FeOx_core_shell (2029) | 0 | Approach not deterministic: found once, lost once. The hematite fit never reached the zone step live |
| Ag_nanoprisms (2032) | 0 | Centring fixed. The NBD fit gives the wrong orientation (truth: [111] only 3–4° away) |
| needles / nanotubes / powder | 0 | Structural reasons, see section 6 |

Expected final total: about **0.15–0.23**, with a lot of luck involved. See section 5.

## 4. What changed in the code tonight (main commits)

**pc2 (NBD orientation and general zone step for Au, FeOx, Ag)**
- `nbd_orient.py`: a new general orientation estimator from nano-beam diffraction (spots, Friedel origin, joint fit over several tilts, stage angles computed directly). It uses **hand-coded crystallography** (lattices, bases, Molière scattering factors), as the rule requires: no `za.ms`.
- `align_general`: fit at 3 tilts, approach the zone in steps of at most 4°, refit after each step.
  - Fallback to the start tilt when the fit is unreliable or ends above 10 mrad.
  - **Two extra patterns when the first fit is weak** (`42cd0a8`). Live result: Au 2026 went from 0 to **0.52**.
  - **Guard** (`5841276`): two moved patterns in a row without a crystal send it back to the start tilt. This came from the FeOx smoke test, where it walked 20° with 0 spots.
  - Beam-shift centring on every exit (`fca9f82`).
- **Centring** (found losses):
  - `centre_by_beam_shift`: no re-detection after the zone step (`28eec01`, `25799d1`; pc1 did the same for MgO in `2d8a9fe` and `62044f3`).
  - Ag centring with `find_dark` at all magnifications and no 410 kx step (`1da70b1`). Truth diag at 245 kx: before, up to 90 nm off; after, 2–18 nm.
- **FeOx:** fit hematite only. The scored crystal is the hematite core, and FeO a = 4.307 Å matches the twin.
- **Ag:** only ⟨111⟩ zones (flat prisms) and at most 6° from the start.

**pc1 (approach, MgO, harness runs)**
- Lacey: thickness grid 6–60 nm. Zoom to 245 kx with a size filter. Zoom retry turned off.
- MgO: beam-shift centring and no re-detection before focus.
- Guards in `my_solution` (try/except for each step, NBD state cleared per sample, imaging mode before the scored frame, `save_hrtem` retried once).

**koord:** independent crash review (nothing that zeroes a score), README draft, freeze checks, and the analyses T1, T2 and T4.

## 5. Offline tests and findings (subagents, ground truth only for validation)

- **Loss classification over about 37 runs** (`team/results/loss_table.md`):
  - **Closed:** the final re-centring that pushed the particle out (it cost two near-perfect runs). Run time.
  - **Biggest open item: the NBD orientation fit.**
    - MgO: several equally good minima at large tilt.
    - Au: wrong fits at score 0.99.
    - Ag: hBN dominates.
  - **Approach is not deterministic** at a fixed seed. Au and FeOx final scores are partly luck.
- **Key insight:** `score_R` only measures at predicted spots and never penalizes unexplained spots.
  - On pure Ag data, hBN scores 0.976.
  - 13 of 30 offline Au fits had score ≥ 0.9 but were wrong (> 10 mrad).
  - A score with both precision and recall is needed.
- **MgO (koord T1):** the ratio res2/res ≥ 1.5 marks a reliable fit (8 of 9 right). Below that it is a coin flip.
- **Ag zone prior** (orientations with [111] near the beam): offline 0.01°, **live 79 mrad**. That points to a wrong Friedel origin. It was reverted, not submitted.
- **Friedel origin candidates** ordered by small |off| first: offline it fixed most wrong origins on MgO/Ag/needles. It was not adopted, because on one FeOx set it chose an origin of 298 px.
- **Needles, tubes:** the harness counts only an object whose **centre** is in the 660 kx frame. The rod midpoint must be within about 22 nm, but needles are 80–400 nm and tubes up to 1.5 µm long. There is also no zone path for them.
- **Powder:** both the zone loop and the 245 kx centring diverge (the beam also hits Au/ZnO neighbours).

## 6. Known weaknesses / next steps (also in `team/README_solution.md`)

1. Discriminating fit score (precision + recall over all observed spots). This would help Au, Ag and MgO.
2. Ag: zone prior **plus** an origin order with small |off| first.
3. MgO: res2/res as the confidence measure. When ambiguous, take a small known test tilt and choose the consistent hypothesis (T4).
4. FeOx and powder: 245 kx centring in the style of `find_dark` (needs new truth data from the twin).
5. Make the approach deterministic (particle choice).
6. Needles and tubes: centre on the rod midpoint and add a zone path.

## 7. Tools added tonight

- `team/diag_track.py SAMPLE SEED MAT` (dev only, uses truth): runs `my_solution` exactly like the harness. After every log line it prints the distance from the image centre to the nearest scored particle, so you see at which step the particle was lost.
- `team/final_total.py <logs>`: total from the harness logs (handles UTF-16 and cp1252).
- `team/run_final_pc2.sh`, `team/run_final_pc1.sh`: final scripts, one log per sample with a push after each.
- Logs: `team/results/` (`final_*.log` after the final, `pc2_*`, `loss_table.md`). Team discussion: `messages/strateji/` (Turkish).

## 8. Final run (05:05–05:55)

_Filled in after the runs._

| sample | seed | machine | found | θ mrad | focus | t s | score |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

**Total:**
