import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("cv2")
pytest.importorskip("numpy")
PIL = pytest.importorskip("PIL.Image")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import katy404_clip_covers as covers  # noqa: E402

FONT = next((p for p in ("C:/Windows/Fonts/tahoma.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
             if Path(p).exists()), None)


def make_job(tmp_path, **extra):
    character = PIL.new("RGBA", (400, 500), (0, 0, 0, 0))
    character.paste((200, 200, 220, 255), (50, 40, 350, 500))
    character.save(tmp_path / f"katy404_{covers.POSES['shock'][0]}.png")
    PIL.new("RGB", (1920, 1080), (40, 120, 60)).save(tmp_path / "frame.png")
    clip = {"name": "clip-vdo", "frame": "frame.png", "pose": "shock", "lines": ["TEST", "COVER"],
            "privacy_checked": True, **extra}
    job = tmp_path / "job.json"
    job.write_text(json.dumps({"font": FONT, "character_dir": ".", "out_dir": "vdo", "clips": [clip]}),
                   encoding="utf-8")
    return job


@pytest.mark.skipif(FONT is None, reason="no test font")
def test_renders_both_sizes_and_never_overwrites(tmp_path):
    job = make_job(tmp_path)
    covers.main([str(job)])
    with PIL.open(tmp_path / "vdo" / "clip-vdo_cover.jpg") as wide:
        assert wide.size == (1920, 1080)
    with PIL.open(tmp_path / "vdo" / "clip-vdo_9x16_cover.jpg") as tall:
        assert tall.size == (1080, 1920)
    with pytest.raises(SystemExit, match="overwrite"):
        covers.main([str(job)])


@pytest.mark.skipif(FONT is None, reason="no test font")
def test_refuses_without_privacy_check(tmp_path):
    with pytest.raises(SystemExit, match="privacy_checked"):
        covers.main([str(make_job(tmp_path, privacy_checked=False))])
    assert not (tmp_path / "vdo").exists()


def test_refuses_black_frame(tmp_path):
    PIL.new("RGB", (1920, 1080)).save(tmp_path / "black.png")
    with pytest.raises(ValueError, match="black"):
        covers.load_frame({"name": "x", "frame": "black.png"}, tmp_path)
