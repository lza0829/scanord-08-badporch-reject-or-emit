#!/bin/sh
set -e
ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/data/runs"
mkdir -p "$OUT"
cd "$ROOT"

sh scripts/run_sim.sh
sh scripts/run_mid.sh
sh scripts/run_porch.sh
sh scripts/run_synth.sh
sh scripts/run_dual.sh
sh scripts/run_batch.sh
sh scripts/run_shoulder.sh
# 通关总页：机制合取必须健康（conj.txt=CONJ_PASS）；
# 货物放行结论按当前肩宽口径落盘（reject→DELIVERY_REJECT，deliver→DELIVERY_PASS）。
python3 - <<'PY'
import sys
from pathlib import Path
from harness import policy_store, suite
res = suite.run_suite()
mode = policy_store.current_mode()
expect_delivery = (mode == policy_store.DELIVER)
healthy = bool(res["ok"])
delivery_ok = bool(res["delivery_pass"]) == expect_delivery
if not (healthy and delivery_ok):
    sys.exit(1)
PY

grep -q "SIM_SUITE_PASS" "$OUT/sim.log"
grep -q "XY_PASS" "$OUT/xy.log"
grep -q "MID_PASS" "$OUT/mid.log"
grep -q "PORCH_PASS" "$OUT/porch.log"
grep -q "SYNTH_PASS" "$OUT/synth.log"
grep -q "DUAL_PASS" "$OUT/dual.log"
grep -q "BATCH_PASS" "$OUT/batch.log"
grep -q "SHOULDER_PASS" "$OUT/shoulder.log"

if [ "$(cat "$OUT/policy_state.txt")" = "reject" ]; then
  grep -q "DELIVERY_REJECT" "$OUT/delivery.txt"
else
  grep -q "DELIVERY_PASS" "$OUT/delivery.txt"
fi

echo "ALL_CONJ_PASS"
