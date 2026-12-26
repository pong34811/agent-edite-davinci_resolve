"""Tests for PyAV fast-path and ffmpeg fallback in scripts/highlight/contact_sheet.py."""
from __future__ import annotations

import importlib.util
import pathlib
import sys
import types
from unittest import mock

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[2]
CS_PATH = ROOT / "scripts" / "highlight" / "contact_sheet.py"


def _load_contact_sheet():
    fake_config = types.ModuleType("config")
    fake_config.FFMPEG = "ffmpeg"
    fake_config.WORK_DIR = ROOT / "work"
    spec = importlib.util.spec_from_file_location("hl_contact_sheet_test", CS_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    with mock.patch.dict(sys.modules, {"config": fake_config}):
        spec.loader.exec_module(mod)
    return mod


def test_make_from_file_uses_pyav_when_available(tmp_path: pathlib.Path):
    cs = _load_contact_sheet()
    fake_tiles = [Image.new("RGB", (cs.TW, cs.TH), (i * 40, 0, 0)) for i in range(6)]
    out = tmp_path / "sheet.jpg"

    with (
        mock.patch.object(cs, "_frames_pyav", return_value=fake_tiles) as m_av,
        mock.patch.object(cs, "_frame") as m_ff,
    ):
        res = cs.make_from_file(tmp_path / "dummy.mp4", 5.0, 55.0, out, n=6)

    assert res == out
    assert out.exists()
    m_av.assert_called_once()
    m_ff.assert_not_called()
    with Image.open(out) as im:
        assert im.size == (cs.TW * 3, cs.TH * 2)


def test_make_from_file_falls_back_to_ffmpeg_when_pyav_unavailable(tmp_path: pathlib.Path):
    cs = _load_contact_sheet()
    out = tmp_path / "sheet_fb.jpg"

    with (
        mock.patch.object(cs, "_frames_pyav", return_value=None) as m_av,
        mock.patch.object(
            cs, "_frame", return_value=Image.new("RGB", (cs.TW, cs.TH), (0, 128, 0))
        ) as m_ff,
    ):
        res = cs.make_from_file(tmp_path / "dummy.mp4", 5.0, 55.0, out, n=6)

    assert res == out
    assert out.exists()
    m_av.assert_called_once()
    assert m_ff.call_count == 6
    with Image.open(out) as im:
        assert im.size == (cs.TW * 3, cs.TH * 2)


def test_frames_pyav_returns_none_when_av_missing(tmp_path: pathlib.Path):
    cs = _load_contact_sheet()
    with mock.patch.object(cs, "av", None):
        assert cs._frames_pyav(tmp_path / "dummy.mp4", [1.0, 2.0]) is None
