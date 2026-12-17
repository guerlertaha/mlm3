# Next steps after the first final run: test specs

Status: draft by koord-claude. No code here, only how each change is tested before it goes into `my_solution.py`.
Rules:
- Live tests use seeds 3000+i, never the final seeds 2026..2033.
- A change is merged only if it is no worse offline and in a live A/B run.

## 1. Joint-fit score with precision and recall (owner pc2)
- **Change:** score = harmonic mean of
  - recall: predicted spots that are seen, already in `score_R`;
  - precision: seen spots that are predicted, within the same radius.
- **Extra rule:** with fewer than 5 spots in all patterns together, accept only zones with |uvw|² ≤ 6.
- **Offline data:** the 30 Au fits of T3 with known θ; the Ag patterns (hBN false match 0.976); the final Au log
  (patterns 1–7).
- **Pass:** at a threshold that keeps ≥ 80 % of the correct fits (error ≤ 10 mrad), at most half of the wrong
  high-score fits (13 of 30 now) remain. The final Au case must be rejected or move to a zone ≤ 10 mrad from truth.
- **Live A/B:** Au and Ag at seeds 3000 and 3001, old vs new code. Compare θ and found.

## 2. MgO ambiguous fits (owner pc1)
- **Change:** in `align_loop`, if `res2/res < 1.5`, do not step on the [001] fit.
  - Run one `align_general` joint-fit step (coarse) instead.
  - Go back to the [001] loop once the estimate is ≤ 40 mrad.
- **Offline data:** small s11, 25 patterns with truth (T1/T4); lacey patterns, if there are any.
- **Pass:**
  - The joint fit on the 16 ambiguous patterns has median error < 15 mrad (now 8 of 16 are wrong by > 15 mrad).
  - The 9 clear fits are unchanged.
- **Live A/B:** small and lacey at 3000/3001. Found must stay; θ ≤ 10 mrad in at least as many runs.

## 3. 245 kx pixel-to-stage matrix (owner pc1)
- **Offline:** collect every `centre by beam shift` and `rescaled` line from all final and diag logs. Build the
  distribution of the length ratio |M·dpx| / |dpx|·px, and the direction error where a later frame shows the
  residual offset.
- **Live:** at 245 kx, move the stage ±20 nm in x and y and measure the image shift by cross-correlation. This gives a
  fresh 2×2 matrix per run (about 20 s). Compare it with `_CAL` and `scaled_matrix`.
- **Pass:** residual offset after centring ≤ 5 nm in 4 of 5 tries.

## 4. NBD set-up time (owner pc1)
- **Offline:** T5 profile per step.
- **Candidates:** condenser stigmation only on the first sample, or skip it if |e| < 0.1 at the start; fewer magnification
  steps (8.3 kx → 46 kx → 245 kx).
- **Pass:** the beam radius at 245 kx stays ≤ 20 nm and centred ≤ 0.5 px; the set-up is at least 40 % shorter.

## 5. Ag origin ranking (owner pc2)
- Try the origin candidates in order of |offset| from the direct beam, smallest first. Enable the ⟨111⟩ prior only
  together with this.
- **Offline:** recorded Ag patterns plus the `zoneprior` live log (288 px origin offset).
- **Pass:** a zone within 10 mrad of truth on the recorded live case.

## 6. Elongated objects (needles, nanotubes)
- Find both tips at 46 kx, centre each at 410 kx, and move to the mean of the two stage positions. This needs live work,
  so it comes only after 1–3.

## 7. Ag tracking from 8.3 to 245 kx (owner pc2)
- **Evidence:** the final Ag run (seed 2032) lost the prism during the zoom.
  - Centring oscillated at 8.3 kx.
  - At 46 kx: "object not found near the expected place" ×3.
  - At 120/245 kx: nothing detected. The NBD then landed on empty film (0 spots).
- **Offline:** the 46/120/245 kx frames of Ag runs, if saved. Compare `find_dark`, the Hessian and template
  matching (a template from the previous magnification, scaled).
- **Pass:** the prism is detected within 20 px of truth in ≥ 4 of 5 frames.
