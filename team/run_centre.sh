#!/bin/bash
# dev-centre test: old MgO alignment (MGO_COARSE=0) + closed-loop beam-shift centring. Logs: team/results/ctr_*.log
TEAM=$(cd "$(dirname "$0")/.." && pwd)
CH=$(cd "$TEAM/../MLM3_Challenges" && pwd)
PY=${PY:-python}
SEEDS=${@:-3001 3002 3003}
cd "$CH" || exit 1
for seed in $SEEDS; do
  for s in MgO_small_cubes MgO_cubes_on_lacey MgO_Au_ZnO_powder; do
    log=$TEAM/team/results/ctr_${s}_${seed}.log
    echo "=== $s seed $seed  $(date +%H:%M:%S)"
    MGO_COARSE=0 $PY -u -W ignore -m mlm3.zone_axis "$TEAM/team/my_solution.py" --samples $s --seed $seed \
      --out zone_axis_runs_ctr > "$log" 2>&1
    grep -E '^\{"sa' "$log" | cut -c1-200; grep -E '^score' "$log"
  done
done
echo "done $(date +%H:%M:%S)"
