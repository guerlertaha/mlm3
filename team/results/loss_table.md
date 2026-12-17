# Loss-mechanism table, MLM3 Challenge 3.11 (state at 04:25, HEAD 697b2dd)

Sources: team/results/*.log, ~/hackathon/harness_*.log and diag_*.log ([truth] lines), messages/strateji/*.md and messages/*.md, git log. Times are local file mtimes and local commit times. Duplicate logs are merged (harness_ag2032 = pc2_ag2032, harness_ag2032b = pc2_ag2032_111, harness_au3 = pc2_au2026_run3, harness_au2026_pre = pc2_au2026_regr, harness_feox2029(b) = pc2_feox2029(_hematite)). Seed 2026+i is the final seed for sample i: Au 2026, lacey 2027, small 2028, FeOx 2029, tubes 2030, needles 2031, Ag 2032, powder 2033.

Category codes:
- **S** = search (wrong object or no object)
- **Z** = zoom tracking lost (46/120 kx)
- **D** = 245 kx detection/centring drift
- **N** = NBD fit wrong or no fit
- **W** = tilt walk (particle lost while tilting)
- **C** = final re-centring (centre_nearest) moved the particle
- **T** = time

| sample (seed) | run (end time) | found (offset) | θ mrad | score | mechanism | evidence | fixed by (commit, time) |
|---|---|---|---|---|---|---|---|
| Au (2026) | run1 (23:38) | yes 0.20 | 34.9 | 0 | N (no zone step for Au yet) | no general aligner existed | dd25c9f align_general (02:57) |
| Au (2026) | full1 (02:50) | yes 0.05 | 106 | 0 | N (no zone step) | `zone axis: None` | dd25c9f (02:57) |
| Au (2026) | harness_au_feox (03:09) | yes 0.11 | 145 | 0 | N (wrong fit, tilted to α −3, β 7.8) | Au fit before the transmitted-beam/0.8 guards | 8e6fcdb (03:04, probably not in this run) and 2bcc39f fallback (03:21) |
| Au (2026) | harness_au2 (03:23) | **no 0.40** | **2.4** | 0 | **C** | zone reached at 1.1 mrad, then the 245 kx centre_nearest pushed the particle out | 28eec01 beam-shift centring, skip centre_nearest (03:25) |
| Au (2026) | run3 (03:29) | yes 0.24 | 0.8 | **0.715** | none (offset 0.24 is very close to the 0.25 limit) | | |
| Au (2026) | regr (03:58) | yes 0.03 | 30.2 | 0 | N (wrong fit, score 0.93, predicted 0.5 mrad) + S (another particle; approach not deterministic, 62 objects) | the 14 nm beam probably sees several Au particles | **open** |
| Au (2026) | diag_au2026 (04:18) | yes 0.06 | 89 | 0 | N (no fit, joint score 0 → stays at the start tilt) | truth: particle within 1–6 nm the whole time | 42cd0a8 "weak first fit → 2 more patterns" (04:23) |
| Au (2026) | diag_au2026b (still running at 04:22) | n/a | (estimate 0.16) | n/a | possibly C/W: after the zone step truth is 19.3 nm, the found limit is about 23 nm | 42cd0a8 is active: Au fit 0.986 → [3 2 −1] | open (margin) |
| lacey (2027) | run2 (00:14) | no | – | 0 | N (NBD set-up lost the beam at 21.5 kx) + Z (zoom False) | | beam set-up rework 9852c16 (00:08) / 06a120d (02:14) |
| lacey (2027) | run3 (00:49) | no | – | 0 | Z (zoom False) + N (68 → 71 mrad after a full step) | | 565b696 trust region (00:57) |
| lacey (2027) | run4 (01:31) | yes 0.24 | 75.8 | 0 | N/W (step 41 → 95 mrad, τ jumped: other cube or sign flip) + ValueError crash; T (898 s, stig limit cycle) | | 565b696 / 06a120d stig damping (02:14) |
| lacey (2027) | run5 (02:10) | yes 0.10 | 0.0 | **0.653** | T only (882 s, factor 0.67, stig limit cycle 365 s) | | 06a120d / 980a17c (02:14/02:29) |
| lacey (2027) | full1 (02:50) | no | – | 0 | D (245 kx "not found" ×4, poor NBD res 0.20 at 90 mrad) | | 67f1ed0 245 kx size filter (03:23) |
| lacey (2027) | run7 (03:23) | no | – | 0 | D (120→245 kx jump: 82 px, tracking jumped to a strand blob) → N | koord 0725 note | 67f1ed0 (03:23, run 7 started before it) |
| lacey (2027) | run9 (03:51) | yes 0.14 | 13.5 | 0 | Z (46 kx lost, but the cube stayed in the field) + **N** (thickness grid ≤33 nm, ambiguous minima 13–101 mrad) | koord 0915 diagnosis | f1033d4 thickness grid 6–60 nm (04:11, **not verified live**: run 12 stopped, run 14 pending) |
| small (2026) | run1 (23:38) | no 0.34 | 76 | 0 | N (no zone step) + D (410 kx centring) | | 426d09b/9852c16 |
| small (2026) | run2 (00:14) | no | – | 0 | N (NBD set-up lost the beam, beam state not restored → focus 0) | | imaging_beam restore / edea05b (03:31) |
| small (2026) | run3 (00:49) | no | – | 0 | S/height (wobbler spread 2777 nm, z moved by −3 µm) + N (poor fit, stop) | | 41bebbb wobbler guard (00:42) |
| small (2026) | run4 (01:31) | yes 0.14 | 0.19 | **0.705** | none (T: 492 s, failed zoom took ~100 s) | | zoom skipped for MgO, 644718e (01:25) |
| small (2026) | run5 (02:10) | yes 0.06 | 29.3 | 0 | N (60 mrad estimated as 31, good step rejected as "worse", returned to 0/0) + D (recentre ±8 nm on a 16 nm cube) | pc2 truth diagnosis 0350 | partly (align_loop reject rule); **sign/aliasing still open** |
| small (2026) | full1 (02:50) | yes 0.06 | 1.0 | **0.450** | T (679 s) + focus 0.689 | | |
| small (2028) | run11 (04:07) | **no 0.36** | **0.57** | 0 | **C** (nbd_search left the cube 12 nm off centre, step-6 centre_nearest at 245 kx: 48 → 41 px → lost) | | dd2632c (04:06), 2d8a9fe (04:14), 62044f3 (04:16) |
| small (2028) | run13 (in progress) | ? | ? | ? | N (y sign flip −69 → +59 after a 3° step) | pc1 1010 message | **open** (README known weakness) |
| FeOx (2027) | harness_au_feox (03:09) | **no 0.48** | 231 | 0 | N (wrong FeO fit, score 0.59) → **W** (tilted to α 9.3°, particle lost) | | 2bcc39f fallback below 0.8 (03:21), e3c40c9 hematite only (03:44), fca9f82 beam-shift centring on every exit (04:17) |
| FeOx (2029) | full1 (02:50) | yes 0.09 | 47.8 | 0 | N (no zone step) + Z (410 kx centred False) | | dd25c9f (02:57) |
| FeOx (2029) | pc2 run (03:35) | yes 0.08 | 257 | 0 | N (joint score 0.77 < 0.8 → stays at the start tilt) | | 39a0305 threshold 0.7 (03:35) + e3c40c9 hematite (03:44), **not verified live** |
| FeOx (2029) | hematite run (03:49) | **no 0.28** | 110 | 0 | **D** (other approach, 18 objects; 245 kx "not found" ×3, 150 px → wrong object, 0 spots, no zone step) | | **open** (find_dark is Ag-only) |
| tubes (2027/2030) | full1 (02:50), run6 (03:23) | no | – | 0 | S/Z (120 kx and 410 kx "no blob"); structural: the score needs the midpoint of a 150–1500 nm tube | | open, triaged out |
| needles (2026/2031) | run1, full1, run6 | no | – | 0 | S (fragments at 8.3 kx, "no blob" at 46 kx; length filter 80–400 nm but needles are 700–1000 nm; no zone path) | | open, triaged out |
| Ag (2032) | full1 (02:50) | no | – | 0 | S (3 candidates, nothing at 46 kx) + Z (120 kx no blob) | | 9562794 defocus ladder (02:56) |
| Ag (2026) | run7 (03:23) | yes 0.10 | 105 | 0 | N (no zone reached, old code) | | 8e6fcdb / 3e92871 |
| Ag (2032) | pc2_ag2032 (03:45) | no | – | 0 | **W** (fit Ag 0.84 → [2 3 0] about 8° away; last pattern 0 spots) + D (first pattern 1 spot: beam on the prism edge) | | 3e92871 ⟨111⟩ only, tilt ≤6° (03:47) |
| Ag (2032) | diag_ag2032 (04:00) | n/a | – | – | Z/D (46 kx "not found" ×3, truth 45–126 nm; 245 kx truth 85–90 nm) | | 1da70b1 find_dark (04:05) |
| Ag (2032) | pc2_ag2032_111 (03:55) | no | – | 0 | **D** (patterns 1/6/0 spots: beam not on the prism before any tilt) | | 1da70b1 find_dark (04:05) |
| Ag (2032) | diag_ag2032c (04:12) | (truth 79 nm at the end → no) | – | 0 | **N** (hBN dominates, no ⟨111⟩ within ±25°, although truth [111] is 3–4° away) + **C** (centre_nearest 18 → 79 nm) | centring was good: 120 kx 0.5 nm, 245 kx 2–18 nm | C: 25799d1 (04:13); N **open** |
| powder (2033 / 2028) | full1 (02:50), run6 (03:23) | no 0.29 / 0.35 | 59 / 117 | 0 | D (245 kx centred False) + N (no zone) | | 480607c size filter (03:24) |
| powder (2033) | run8 (03:36) | no 0.33 | 142 | 0 | D (offset 0.33) + N (beam also hits Au/ZnO neighbours, estimates 23–91 mrad inconsistent, diverges to α −2.9°) | | **open**, triaged out |

## Closed vs open mechanisms (10 lines)
1. **C, final re-centring: closed.** Au (28eec01, 03:25), MgO (dd2632c 04:06, 2d8a9fe 04:14, 62044f3 04:16) and general samples (25799d1 04:13, fca9f82 04:17). This cost two near-perfect runs (Au 2.4 mrad, small 0.57 mrad). Not yet run end-to-end on the frozen HEAD.
2. **T, time: largely closed.** Stig limit cycle damped (06a120d/980a17c), zoom skipped for MgO, speed caps (f024545). Lacey still takes about 850 s (factor ≈0.68).
3. **W, tilt walk: mitigated.** Fallback below 0.8 (2bcc39f), Ag tilt ≤6° (3e92871), beam-shift centring on every exit (fca9f82). There is still no image-based re-centring during large tilts, so FeOx/Au tilts above 5° remain at risk (diag_au2026b ends 19 nm off centre against a ~23 nm limit).
4. **D, 245 kx detection: closed for Ag only** (find_dark, 1da70b1; truth 0.5–18 nm) and partly for lacey/powder (size filter 67f1ed0/480607c). **Open for FeOx** (hematite run: wrong object at 245 kx) and powder (0.29–0.35).
5. **Z, zoom tracking 46/120 kx: open but tolerated.** The lacey run 9 cube survived zoom False. The zoom retry was turned off (510bd60). Tubes and needles fail structurally.
6. **N, NBD fit: the biggest open bucket.** MgO sign/mirror ambiguity (run 13, lacey run 9, small run 5). Lacey thickness grid fixed (f1033d4) but not verified live. Au wrong fit on mixed or neighbour patterns (regr 30 mrad) or no fit (diag 89 mrad), with 42cd0a8 (04:23) as a partial remedy.
7. N, continued: the Ag fit is hBN-dominated and finds no ⟨111⟩ although truth is 3–4° away (open). FeOx hematite-only fit plus the 0.7 threshold were never exercised live, because both FeOx 2029 runs never reached a valid fit.
8. **S, search/approach: open.** The approach is not deterministic at a fixed seed (Au regr picked another particle, FeOx got 18 objects instead of 8), so final scores for Au and FeOx are luck-dependent. Needles and tubes stay at 0 by design (midpoint criterion, no zone path).
9. Reproducible score so far: Au 0.715 (run3), small 0.45–0.705, lacey 0.653 (run5, older seed path). Every other sample has never scored >0. Expected final ≈ (0.7 + 0.5 + 0–0.6) / 8 ≈ 0.15–0.23, with a small upside from FeOx/Ag.
10. Highest-value open items after the freeze: MgO fit sign disambiguation (test tilt or v2), FeOx 245 kx centring (find_dark-style), and Au multi-particle pattern rejection.
