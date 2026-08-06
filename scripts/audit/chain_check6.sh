#!/usr/bin/env bash
# Chain: wait for plant re-fetch to succeed, then build the production classifier (Check 6).
# Persistent (nohup). Advances the critical path without waiting on the agent.
set -uo pipefail
PROJ=/ifs1/User/liyaning/kuanfulong1
. "$PROJ/scripts/lib_gates.sh"

echo "[chain6] waiting for plant_refetch to finish ..."
while pgrep -f "[p]lant_refetch.sh" > /dev/null 2>&1; do sleep 30; done

# refetch must have produced a complete plant library (no fetch_failures.tsv remaining)
if [ -e "$PROJ/ref/k2_targeted_src/plant/fetch_failures.tsv" ]; then
  hard_stop CHECK6 plant_refetch "plant library still incomplete after refetch — v19 forbids incomplete-library build" \
    "chain_check6" 1 "$PROJ/ref/k2_targeted_src/plant/fetch_failures.tsv" "" "" NO
fi
echo "[chain6] plant library complete -> building production classifier"
bash "$PROJ/scripts/build_production_classifier.sh"
RC=$?
echo "[chain6] classifier build rc=$RC"
exit $RC
