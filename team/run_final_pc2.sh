#!/bin/bash
# pc2 half of the final run (seed = 2026 + index): Au, FeOx, Ag, needles, tubes. Each sample: own UTF-8 log, commit, push.
source ~/hackathon/env.sh
TEAM=$(cd "$(dirname "$0")/.." && pwd)
cd "$TEAM/team" || exit 1
python -W ignore -c "
from mlm3 import edmore; edmore.setup()
from autoscript_tem_microscope_client import TemMicroscopeClient
m = TemMicroscopeClient(); m.connect('127.0.0.1', 7524)
print('lod:', m.service.autoscript.server.configuration.get_value('twin.lod=auto'))"
for spec in "Au_on_holey_carbon 2026" "FeOx_core_shell 2029" "Ag_nanoprisms 2032" "needles_on_holey 2031" "nanotubes_on_lacey 2030"; do
  set -- $spec
  log=$TEAM/team/results/final_$1.log
  echo "=== $1 seed $2  $(date +%H:%M:%S)"
  python -u -W ignore -m mlm3.zone_axis my_solution.py --samples $1 --seed $2 --out zone_axis_runs_final > "$log" 2>&1
  grep -E '^\{"sa' "$log" | cut -c1-260
  (cd "$TEAM" && git add "team/results/final_$1.log" && git commit -qm "pc2: final $1 seed $2" \
     -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" && git pull --rebase --autostash -q origin main && git push -q origin main) \
     || echo "PUSH FAILED $1"
done
echo "=== done $(date +%H:%M:%S)"
