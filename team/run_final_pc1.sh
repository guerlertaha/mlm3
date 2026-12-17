#!/bin/bash
# pc1 half of the final run (seed = 2026 + index in SAMPLES): most valuable first. Each sample: own UTF-8 log, push.
# Run from Git Bash. PY: python of the venv with the AutoScript client (default: python on PATH).
TEAM=$(cd "$(dirname "$0")/.." && pwd)
CH=$(cd "$TEAM/../MLM3_Challenges" && pwd)
PY=${PY:-python}
cd "$CH" || exit 1
$PY -W ignore -c "
from mlm3 import edmore; edmore.setup()
from autoscript_tem_microscope_client import TemMicroscopeClient
m = TemMicroscopeClient(); m.connect('127.0.0.1', 7524)
print('lod:', m.service.autoscript.server.configuration.get_value('twin.lod=auto'))"
for spec in "MgO_small_cubes 2028" "MgO_cubes_on_lacey 2027" "MgO_Au_ZnO_powder 2033" "nanotubes_on_lacey 2030"; do
  set -- $spec
  log=$TEAM/team/results/final_$1.log
  echo "=== $1 seed $2  $(date +%H:%M:%S)"
  $PY -u -W ignore -m mlm3.zone_axis "$TEAM/team/my_solution.py" --samples $1 --seed $2 --out zone_axis_runs_final > "$log" 2>&1
  grep -E '^\{"sa' "$log" | cut -c1-260
  (cd "$TEAM" && git add "team/results/final_$1.log" && git commit -qm "pc1: final $1 seed $2" \
     -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" && git pull --rebase --autostash -q && git push -q) \
     || echo "PUSH FAILED $1"
done
echo "=== done $(date +%H:%M:%S)"
