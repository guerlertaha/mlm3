#!/bin/bash
# pc1 half of the final run (seed = 2026 + index in SAMPLES): most valuable first. Each sample: own UTF-8 log, push.
PY=/c/Users/mikai/mlm3/venv/Scripts/python.exe
CH=/c/Users/mikai/mlm3/MLM3_Challenges
TEAM=/c/Users/mikai/mlm3/mlm3-team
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
  $PY -u -W ignore -m mlm3.zone_axis ../mlm3-team/team/my_solution.py --samples $1 --seed $2 --out zone_axis_runs_final > "$log" 2>&1
  grep -E '^\{"sa' "$log" | cut -c1-260
  (cd "$TEAM" && git add "team/results/final_$1.log" && git commit -qm "pc1: final $1 seed $2" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" && git pull --rebase -q && git push -q) 2>&1 | tail -1
done
echo "=== done $(date +%H:%M:%S)"
