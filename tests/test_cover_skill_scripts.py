"""Helper scripts shipped inside the cover skills (offline)."""
import importlib.util
import subprocess
import sys
from pathlib import Path

from PIL import Image

SKILLS = Path(__file__).resolve().parents[1] / "skills"


def load(rel):
    spec = importlib.util.spec_from_file_location(Path(rel).stem, SKILLS / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_frame_numbers_use_the_real_source_fps(monkeypatch):
    # frame 600 of a 60 fps stream is second 10; the old 30 fps default seeked to second 20
    bg = load("vtuber-cover-source-video/scripts/character_free_bg.py")
    monkeypatch.setattr(bg.subprocess, "run",
                        lambda cmd, **_: subprocess.CompletedProcess(cmd, 0, stdout="60000/1001\n"))
    assert round(bg.source_fps("x.mp4"), 2) == 59.94


def test_same_named_covers_keep_separate_previews(tmp_path, monkeypatch):
    qc = load("vtuber-thumbnail-qc/scripts/qc_previews.py")
    paths = []
    for version, colour in (("v1", "red"), ("v2", "blue")):
        (tmp_path / version).mkdir()
        paths.append(str(tmp_path / version / "cover.jpg"))
        Image.new("RGB", (1280, 720), colour).save(paths[-1])
    out = tmp_path / "qc"
    monkeypatch.setattr(sys, "argv", ["qc_previews.py", *paths, "--out", str(out)])
    qc.main()
    assert {p.name for p in out.glob("*_gray.png")} == {"1_cover_gray.png", "2_cover_gray.png"}
