#!/bin/bash
# A/B test of the MgO coarse approach (dev branch). Per sample and seed: old (MGO_COARSE=0) then new (MGO_COARSE=1).
# Run from Git Bash, twin on port 7524 must be running. PY: venv python with AutoScript. Logs: team/results/ab_*.log
# Usage: PY=/path/to/venv/python bash team/run_ab_mgo.sh [seed ...]   (default seed 3000)
TEAM=$(cd "$(dirname "$0")/.." && pwd)
CH=$(cd "$TEAM/../MLM3_Challenges" && pwd)
PY=${PY:-python}
SEEDS=${@:-3000}
cd "$CH" || exit 1
for seed in $SEEDS; do
  for s in MgO_small_cubes MgO_cubes_on_lacey MgO_Au_ZnO_powder; do
    for v in 0 1; do
      log=$TEAM/team/results/ab_${s}_${seed}_coarse${v}.log
      echo "=== $s seed $seed coarse=$v  $(date +%H:%M:%S)"
      MGO_COARSE=$v $PY -u -W ignore -m mlm3.zone_axis "$TEAM/team/my_solution.py" --samples $s --seed $seed \
        --out zone_axis_runs_ab > "$log" 2>&1
      grep -E '^\{"sa' "$log" | cut -c1-260
    done
  done
done
echo "done $(date +%H:%M:%S)"
