# -*- coding: utf-8 -*-
"""肩宽非法对外交付口径的持久化开关。

口径两面对整个系统必须一致（RTL 宏头、harness 判定、通关总页、前端灯色）：
- reject  拒收无成品：非法肩样本不得产出任何可交付成品节拍，通关总页判灭
- deliver 仍交节拍：  非法肩样本仍产出可核对成品节拍，通关不得仅因肩宽非法空过，
                      非法肩提示依旧点亮
状态落在 data/runs/policy_state.txt（docker 卷挂载），冷启动后沿用同一口径；
rtl/porch_policy.vh 是同一份状态的 RTL 投影，每次仿真/综合前由本模块重生成。
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "data" / "runs"
STATE = RUNS / "policy_state.txt"
HEADER = ROOT / "rtl" / "porch_policy.vh"

REJECT = "reject"
DELIVER = "deliver"
MODES = (REJECT, DELIVER)
DEFAULT_MODE = REJECT

MODE_CN = {
    REJECT: "拒收无成品",
    DELIVER: "仍交节拍",
}


def current_mode() -> str:
    """读取持久化口径；冷启动或状态损坏时回落到默认口径（拒收）。"""
    try:
        raw = STATE.read_text(encoding="utf-8").strip().lower()
    except FileNotFoundError:
        return DEFAULT_MODE
    return raw if raw in MODES else DEFAULT_MODE


def set_mode(mode: str) -> str:
    mode = (mode or "").strip().lower()
    if mode not in MODES:
        raise ValueError(f"未知肩宽口径: {mode!r}，只支持 {MODES}")
    RUNS.mkdir(parents=True, exist_ok=True)
    STATE.write_text(mode + "\n", encoding="utf-8")
    write_header(mode)
    return mode


def write_header(mode: str | None = None) -> Path:
    """把当前口径投影成 RTL 宏头，保证仿真/综合与 harness 同口径。"""
    mode = mode or current_mode()
    if mode not in MODES:
        mode = DEFAULT_MODE
    reject_macro = 1 if mode == REJECT else 0
    HEADER.write_text(
        "`ifndef SCANORD_PORCH_POLICY_VH\n"
        "`define SCANORD_PORCH_POLICY_VH\n\n"
        "// 本文件由 harness/policy_store.py 按持久化口径自动生成，请勿手改。\n"
        "// 1 = 拒收无成品；0 = 仍交节拍（非法肩提示在两种口径下均点亮）。\n"
        f"`define PORCH_POLICY_REJECT {reject_macro}\n\n"
        "`endif\n",
        encoding="utf-8",
    )
    return HEADER


def is_reject(mode: str | None = None) -> bool:
    return (mode or current_mode()) == REJECT
