"""
场序控制面：只回 title/summary/lines/table/report/ok，禁止把原始结构包甩给页面。
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from harness import dual_slot, policy_store, shoulder_policy, suite

app = FastAPI(title="场序", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def ui_only(payload: dict) -> dict:
    out: dict[str, Any] = {
        "title": payload.get("title") or "",
        "summary": payload.get("summary") or "",
        "lines": list(payload.get("lines") or []),
    }
    if payload.get("table") is not None:
        out["table"] = payload["table"]
    if payload.get("report"):
        out["report"] = payload["report"]
    if "ok" in payload:
        out["ok"] = bool(payload["ok"])
    if "delivery_pass" in payload:
        out["delivery_pass"] = bool(payload["delivery_pass"])
    return out


@app.get("/api/health")
def health():
    return ui_only(
        {
            "title": "健康",
            "summary": "场序控制面可用",
            "lines": ["扫描线时序观测就绪"],
            "ok": True,
        }
    )


@app.get("/api/catalog")
def api_catalog():
    return ui_only(suite.catalog_view())


@app.post("/api/hline")
def api_hline():
    return ui_only(suite.run_simulation())


@app.get("/api/vline")
def api_vline():
    return ui_only(suite.vline_view())


@app.get("/api/sync")
def api_sync():
    return ui_only(suite.sync_view())


@app.post("/api/porch")
def api_porch():
    return ui_only(suite.run_porch())


@app.get("/api/window")
def api_window():
    return ui_only(suite.window_view())


@app.get("/api/coords")
def api_coords():
    return ui_only(suite.coords_view())


@app.post("/api/mid")
def api_mid():
    return ui_only(suite.run_mid())


@app.post("/api/synth")
def api_synth():
    return ui_only(suite.run_synth())


@app.get("/api/dual")
def api_dual():
    return ui_only(dual_slot.dual_view())


@app.post("/api/neighbor")
def api_neighbor():
    return ui_only(suite.run_neighbor())


class ShoulderMode(BaseModel):
    mode: str


@app.get("/api/shoulder")
def api_shoulder():
    return ui_only(shoulder_policy.shoulder_view())


@app.get("/api/shoulder/mode")
def api_shoulder_mode():
    mode = policy_store.current_mode()
    return ui_only(
        {
            "title": "肩宽口径",
            "summary": f"当前口径：{policy_store.MODE_CN[mode]}",
            "lines": [
                f"mode={mode}",
                "reject=拒收无成品（非法肩零成品、通关判灭）",
                "deliver=仍交节拍（非法肩照产成品、提示标红）",
                "口径持久化，冷启动沿用同一套规则。",
            ],
            "ok": True,
        }
    )


@app.post("/api/shoulder/mode")
def api_shoulder_set(payload: ShoulderMode):
    try:
        mode = policy_store.set_mode(payload.mode)
    except ValueError as exc:
        return ui_only(
            {
                "title": "肩宽口径",
                "summary": "口径切换被拒",
                "lines": [str(exc)],
                "ok": False,
            }
        )
    # 切换后立即按新口径重新核对，返回与新口径一致的结论
    return ui_only(shoulder_policy.shoulder_view())


@app.post("/api/suite")
def api_suite():
    return ui_only(suite.run_suite())


@app.get("/api/guide")
def api_guide():
    return ui_only(suite.guide_view())
