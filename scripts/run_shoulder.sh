#!/bin/sh
# 肩宽非法交付口径激励：宏头已由 harness/policy_store.py 按当前口径生成
set -e
ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/data/runs"
mkdir -p "$OUT"
cd "$ROOT"

RTL="rtl/h_beam.v rtl/v_beam.v rtl/active_window.v rtl/sync_form.v rtl/mid_event.v rtl/frame_stamp.v rtl/porch_book.v rtl/front_class.v rtl/spill_guard.v rtl/origin_pick.v rtl/latch_audit.v rtl/scan_core.v"

iverilog -g2012 -I rtl -o "$OUT/tb_shoulder_policy.vvp" $RTL tb/tb_shoulder_policy.v
vvp "$OUT/tb_shoulder_policy.vvp" | tee "$OUT/shoulder_sim.log"
grep -q "SHOULDER_PASS" "$OUT/shoulder_sim.log"
