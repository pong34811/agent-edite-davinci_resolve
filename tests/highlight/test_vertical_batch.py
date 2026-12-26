"""Offline unit tests for scripts/highlight/vertical_batch.py (no Resolve required)."""
from __future__ import annotations

import importlib.util
import json
import pathlib
import sys
from unittest import mock

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
VB_PATH = ROOT / "scripts" / "highlight" / "vertical_batch.py"


def _load_vb():
    spec = importlib.util.spec_from_file_location("highlight_vertical_batch_test", VB_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["highlight_vertical_batch_test"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_format_vertical_name_and_sanitization():
    vb = _load_vb()
    assert vb.format_vertical_name("ช็อตฮาสุด", 1) == "ช็อตฮาสุด_01_9x16"
    assert vb.format_vertical_name('ตกใจ: "เฮ้ย?"', 12) == "ตกใจ เฮ้ย _12_9x16".replace(" _", "_")
    long_title = "ก" * 80
    out = vb.format_vertical_name(long_title, 3, limit=60)
    assert out.endswith("_03_9x16")
    assert len(out) <= 60


def test_duration_validation_skips_bad_and_keeps_valid():
    vb = _load_vb()
    cands = [
        {"id": "short", "source_id": "v1", "title_th": "สั้นเกิน", "start_s": 0.0, "end_s": 10.0},
        {"id": "ok15", "source_id": "v1", "title_th": "พอดี15", "start_s": 20.0, "end_s": 35.0},
        {"id": "ok60", "source_id": "v1", "title_th": "พอดี60", "start_s": 40.0, "end_s": 100.0},
        {"id": "long", "source_id": "v1", "title_th": "ยาวเกิน", "start_s": 110.0, "end_s": 180.0},
    ]
    plan = vb.plan_vertical_batch(cands)
    assert plan["mode"] == "dry-run"
    assert [p["candidate_id"] for p in plan["planned"]] == ["ok15", "ok60"]
    assert [p["name"] for p in plan["planned"]] == ["พอดี15_02_9x16", "พอดี60_03_9x16"]
    skipped_ids = {s["candidate_id"]: s["reasons"] for s in plan["skipped"]}
    assert set(skipped_ids) == {"short", "long"}
    assert any("duration_out_of_range" in r for r in skipped_ids["short"])
    assert any("duration_out_of_range" in r for r in skipped_ids["long"])


def test_sentence_boundary_check_with_and_without_transcript():
    vb = _load_vb()
    sents = [
        {"start": 10.0, "end": 18.0, "text": "ประโยคแรก"},
        {"start": 20.0, "end": 32.0, "text": "ประโยคสอง"},
        {"start": 35.0, "end": 42.0, "text": "ประโยคสาม"},
    ]
    cands = [
        {"id": "mid_in", "source_id": "v1", "title_th": "ตัดกลางหัว", "start_s": 12.0, "end_s": 33.0},
        {"id": "mid_out", "source_id": "v1", "title_th": "ตัดกลางท้าย", "start_s": 9.0, "end_s": 38.0},
        {"id": "clean", "source_id": "v1", "title_th": "ขอบตรง", "start_s": 10.0, "end_s": 32.0},
        {"id": "no_tx", "source_id": "v2", "title_th": "ไม่มีซับ", "start_s": 5.0, "end_s": 25.0},
    ]
    plan = vb.plan_vertical_batch(cands, transcripts_by_source={"v1": sents, "v2": None})
    assert [p["candidate_id"] for p in plan["planned"]] == ["clean", "no_tx"]
    assert plan["planned"][0]["sentence_check"] == "ok"
    assert plan["planned"][1]["sentence_check"] == "skipped_no_transcript"
    skipped = {s["candidate_id"]: s["reasons"] for s in plan["skipped"]}
    assert any("mid_sentence_in" in r for r in skipped["mid_in"])
    assert any("mid_sentence_out" in r for r in skipped["mid_out"])


def test_layout_preserves_aspect_ratio_and_rejects_stretch():
    vb = _load_vb()
    lay = vb.compute_layout(1920, 1080, mode="crop-fill")
    assert lay["stretch_ratio"] == pytest.approx(1.0, abs=1e-4)
    assert lay["scale_x"] == pytest.approx(lay["scale_y"], abs=1e-6)
    assert lay["target_width"] == 1080 and lay["target_height"] == 1920

    fit = vb.compute_layout(1920, 1080, mode="fit-pad")
    assert fit["stretch_ratio"] == pytest.approx(1.0, abs=1e-4)

    with pytest.raises(ValueError, match="stretched"):
        vb.compute_layout(1920, 1080, scale_x=1.0, scale_y=1.5)

    cands = [
        {"id": "stretched", "source_id": "v1", "title_th": "ยืด", "start_s": 0, "end_s": 20, "scale_x": 1.0, "scale_y": 1.3},
        {"id": "ok", "source_id": "v1", "title_th": "ปกติ", "start_s": 30, "end_s": 50},
    ]
    plan = vb.plan_vertical_batch(cands)
    assert [p["candidate_id"] for p in plan["planned"]] == ["ok"]
    assert any("stretched" in r for r in plan["skipped"][0]["reasons"])


def test_idempotent_rerun_skips_existing_and_duplicate_ranges():
    vb = _load_vb()
    inv = {"v1": {"source_id": "v1", "fps": 60, "width": 1920, "height": 1080, "file": "live.mp4"}}
    cands = [
        {"id": "c1", "source_id": "v1", "title_th": "ช็อตแรก", "start_s": 10.0, "end_s": 30.0},
        {"id": "c2", "source_id": "v1", "title_th": "ช็อตซ้ำช่วง", "start_s": 10.0, "end_s": 30.0},
        {"id": "c3", "source_id": "v1", "title_th": "ช็อตใหม่", "start_s": 40.0, "end_s": 65.0},
    ]
    first = vb.plan_vertical_batch(cands, inventory=inv)
    assert [p["name"] for p in first["planned"]] == ["ช็อตแรก_01_9x16", "ช็อตใหม่_03_9x16"]
    assert any("duplicate_range" in r for r in first["skipped"][0]["reasons"])

    existing = {p["name"] for p in first["planned"]}
    second = vb.plan_vertical_batch(cands, inventory=inv, existing_names=existing)
    assert second["planned"] == []
    assert second["summary"]["skipped"] == 3


def test_cli_dry_run_never_connects_to_resolve(tmp_path: pathlib.Path):
    vb = _load_vb()
    cands_p = tmp_path / "candidates.json"
    inv_p = tmp_path / "inventory.json"
    out_p = tmp_path / "plan.json"
    cands_p.write_text(
        json.dumps([
            {"id": "h1", "source_id": "v1", "title_th": "ไฮไลต์หนึ่ง", "start_s": 10.0, "end_s": 35.0},
        ], ensure_ascii=False),
        encoding="utf-8",
    )
    inv_p.write_text(
        json.dumps([
            {"source_id": "v1", "fps": 60, "width": 1920, "height": 1080, "file": "vod.mp4"},
        ]),
        encoding="utf-8",
    )

    with mock.patch.object(vb, "_apply_plan_to_resolve") as m_apply:
        rc = vb.main([
            "--candidates", str(cands_p),
            "--inventory", str(inv_p),
            "--out", str(out_p),
        ])

    assert rc == 0
    m_apply.assert_not_called()
    data = json.loads(out_p.read_text(encoding="utf-8"))
    assert data["mode"] == "dry-run"
    assert data["summary"] == {"total": 1, "planned": 1, "skipped": 0, "applied": 0}
    assert data["planned"][0]["name"] == "ไฮไลต์หนึ่ง_01_9x16"
    assert data["planned"][0]["timeline_settings"] == {"width": 1080, "height": 1920, "fps": 60.0}
