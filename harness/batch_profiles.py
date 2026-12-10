from __future__ import annotations

from pathlib import Path

from harness import policy_store, timing_table
from harness.shoulder_policy import PORCH_KEYS, shoulder_is_illegal

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "data" / "runs"

# (夹具, 期望合法性)：客观合法性与口径无关
BATCH = [
    ("batch_two_good", True),
    ("batch_one_bad_porch", False),
    ("batch_mixed", True),
    ("compact_base", True),
]


def _product_beats(illegal: bool, active_pixels: int, mode: str) -> int:
    if illegal and mode == policy_store.REJECT:
        return 0
    return active_pixels


def run_batch() -> bool:
    mode = policy_store.current_mode()
    rows = []
    good = 0
    bad = 0
    for name, expect_ok in BATCH:
        book = timing_table.read_book(name)
        illegal = shoulder_is_illegal(book)
        legal = not illegal
        match = legal == expect_ok
        active_pixels = int(book.get("active_pixels", "0") or 0)
        beats = _product_beats(illegal, active_pixels, mode)
        warn = "红" if illegal else "绿"
        rows.append(
            f"{name}:{'合法' if legal else '拒收'}:{'对齐' if match else '错位'}"
            f":提示{warn}:成品{beats}:口径{mode}"
        )
        if legal:
            good += 1
        else:
            bad += 1
    # 原门禁：并跑必须能区分好坏（好≥2、坏≥1），合法底线不动
    ok = good >= 2 and bad >= 1
    RUNS.mkdir(parents=True, exist_ok=True)
    (RUNS / "batch_meta.txt").write_text(
        "\n".join(rows) + f"\ngood={good}\nbad={bad}\nmode={mode}\n",
        encoding="utf-8",
    )
    return ok


def batch_view() -> dict:
    mode = policy_store.current_mode()
    ok = run_batch()
    meta = (RUNS / "batch_meta.txt").read_text(encoding="utf-8") if (RUNS / "batch_meta.txt").exists() else ""
    lines = [ln for ln in meta.splitlines() if ln.strip()][:8]
    table_rows = []
    for name, expect_ok in BATCH:
        book = timing_table.read_book(name)
        illegal = shoulder_is_illegal(book)
        active_pixels = int(book.get("active_pixels", "0") or 0)
        beats = _product_beats(illegal, active_pixels, mode)
        table_rows.append(
            [
                name,
                "合法" if expect_ok else "拒收",
                "红" if illegal else "绿",
                str(beats),
                policy_store.MODE_CN[mode],
            ]
        )
    return {
        "title": "并跑时序",
        "summary": "好坏夹具并跑，须能区分合法与拒收；成品/提示按当前肩宽口径" if ok else "并跑未通过",
        "lines": lines or ["尚未并跑"],
        "table": {
            "headers": ["夹具", "客观期望", "非法肩提示", "成品节拍", "交付口径"],
            "rows": table_rows,
        },
        "ok": ok,
    }
