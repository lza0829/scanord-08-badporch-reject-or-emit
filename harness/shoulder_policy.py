# -*- coding: utf-8 -*-
"""非法肩宽对外交付口径的判定与观测。

两套口径（harness/policy_store.py 持久化，RTL 由 porch_policy.vh 同口径投影）：
- reject  拒收无成品：非法肩样本成品节拍数为 0，行距成品灯灭，肩宽门禁判灭
- deliver 仍交节拍：  非法肩样本仍产出整帧成品节拍，肩宽门禁不因肩宽非法空过，
                      但非法肩提示灯在两种口径下都必须点亮（标红）

客观非法判定（与口径无关）：四路肩宽 h_back/h_front/v_back/v_front 任一为 0。
合法肩宽在两种口径下都必须绿灯并照常产出整帧成品节拍。
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from harness import policy_store, timing_table

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "data" / "runs"

# 同一份非法样本在两套口径下必须互斥相反；再加更重非法、非法边界、合法边界。
SHOULDER_SCENARIOS = [
    ("batch_one_bad_porch", False, "非法基准（零行后肩）"),
    ("shoulder_dead_all", False, "更重非法（四路全零肩）"),
    ("shoulder_edge_zero", False, "非法边界（仅场前肩为零）"),
    ("shoulder_edge_min", True, "合法边界（四路最小非零肩）"),
    ("compact_base", True, "合法对照（基线时序）"),
]

PORCH_KEYS = ("h_back", "h_front", "v_back", "v_front")


def shoulder_is_illegal(book: dict[str, str]) -> bool:
    """客观非法判定：任一肩宽缺失或为 0 即非法，与交付口径无关。"""
    for key in PORCH_KEYS:
        try:
            if int((book.get(key) or "0").strip()) <= 0:
                return True
        except ValueError:
            return True
    return False


def expected_product_beats(illegal: bool, active_pixels: int, mode: str) -> int:
    """按口径给出该样本应交付的成品节拍数。"""
    if illegal and mode == policy_store.REJECT:
        return 0
    return active_pixels


def _run_rtl(mode: str) -> tuple[bool, str]:
    policy_store.write_header(mode)
    script = ROOT / "scripts" / "run_shoulder.sh"
    proc = subprocess.run(
        ["sh", str(script)],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=240,
    )
    return proc.returncode == 0, ((proc.stdout or "") + "\n" + (proc.stderr or ""))


def evaluate(mode: str | None = None) -> dict:
    """对五组样本做书册级口径核对，并跑同口径 RTL 激励。"""
    mode = mode or policy_store.current_mode()
    rows: list[list[str]] = []
    details: list[dict] = []
    rtl_ok, rtl_log = _run_rtl(mode)
    all_ok = rtl_ok
    for name, expect_legal, note in SHOULDER_SCENARIOS:
        book = timing_table.read_book(name)
        illegal = shoulder_is_illegal(book)
        active_pixels = int(book.get("active_pixels", "0") or 0)
        product_beats = expected_product_beats(illegal, active_pixels, mode)
        warn_lit = illegal  # 提示灯：非法即红，两种口径一致
        # 货物放行（随口径）：reject 下非法样本判灭，deliver 下非法样本也放行
        gate_pass = (not illegal) or (mode == policy_store.DELIVER)
        # 机制健康只看客观判定是否与夹具期望一致；货物判灭是正确行为，不算机制故障
        if illegal != (not expect_legal):
            all_ok = False
        rows.append(
            [
                name,
                note,
                "非法" if illegal else "合法",
                "红" if warn_lit else "绿",
                str(product_beats),
                "过" if gate_pass else "灭",
            ]
        )
        details.append(
            {
                "name": name,
                "illegal": illegal,
                "warn_lit": warn_lit,
                "product_beats": product_beats,
                "gate_pass": gate_pass,
            }
        )

    # 互斥相反自检：同一非法样本换口径后成品节拍必须互换
    flip_ok = True
    for name, expect_legal, _ in SHOULDER_SCENARIOS:
        if expect_legal:
            continue
        book = timing_table.read_book(name)
        active_pixels = int(book.get("active_pixels", "0") or 0)
        reject_beats = expected_product_beats(True, active_pixels, policy_store.REJECT)
        deliver_beats = expected_product_beats(True, active_pixels, policy_store.DELIVER)
        if not (reject_beats == 0 and deliver_beats == active_pixels and active_pixels > 0):
            flip_ok = False
    all_ok = all_ok and flip_ok

    RUNS.mkdir(parents=True, exist_ok=True)
    (RUNS / "shoulder_meta.txt").write_text(
        "\n".join("|".join(r) for r in rows)
        + f"\nmode={mode}\nrtl_ok={int(rtl_ok)}\nflip_ok={int(flip_ok)}\n",
        encoding="utf-8",
    )
    (RUNS / "shoulder.log").write_text(
        "SHOULDER_PASS\n" if all_ok else "SHOULDER_FAIL\n", encoding="utf-8"
    )
    # 货物放行判定（区别于机制健康 ok）：
    # reject 口径下任何非法样本都不具可交付性 → 放行灯灭；
    # deliver 口径下非法样本仍可交付（提示灯另红）→ 放行灯绿。
    delivery_pass = all(d["gate_pass"] for d in details)
    return {
        "mode": mode,
        "rows": rows,
        "details": details,
        "rtl_ok": rtl_ok,
        "flip_ok": flip_ok,
        "ok": all_ok,
        "delivery_pass": delivery_pass,
        "rtl_log_tail": [ln for ln in rtl_log.splitlines() if ln.strip()][-8:],
    }


def shoulder_view() -> dict:
    mode = policy_store.current_mode()
    res = evaluate(mode)
    mode_cn = policy_store.MODE_CN[mode]
    if mode == policy_store.REJECT:
        rule = "非法肩一律拒收：现场零成品节拍，行距成品灯灭，通关判灭；提示灯标红。"
        verdict = "货物放行灯：灭（存在非法肩样本，拒收口径不予交付）"
    else:
        rule = "非法肩仍交节拍：成品整帧可核对，通关不因肩宽空过；提示灯依旧标红。"
        verdict = "货物放行灯：绿（仍交口径，非法肩样本可交付且提示标红）"
    return {
        "title": "肩宽口径",
        "summary": f"当前口径：{mode_cn}；机制{'全部对齐' if res['ok'] else '存在错位'}",
        "lines": [
            f"交付口径：{mode_cn}（{mode}，冷启动沿用）",
            rule,
            verdict,
            f"RTL 同口径激励：{'通过' if res['rtl_ok'] else '失败'}",
            f"换口径成品节拍互斥相反自检：{'通过' if res['flip_ok'] else '失败'}",
            "非法肩提示灯与行距成品灯、通关总页遵循同一套规则。",
        ],
        "table": {
            "headers": ["夹具", "样本", "肩宽判定", "提示灯", "成品节拍", "肩宽门禁"],
            "rows": res["rows"],
        },
        # ok=机制健康（规则被正确执行，两口径都应过）；delivery_pass=货物放行（随口径翻转）
        "ok": res["ok"],
        "delivery_pass": res["delivery_pass"],
    }
