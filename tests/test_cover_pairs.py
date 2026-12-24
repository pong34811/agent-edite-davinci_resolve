import json

import pytest
from PIL import Image, ImageFont

from scripts import cover_pairs


def test_two_pairs(tmp_path, monkeypatch):
    Image.new("RGB", (60, 40), "blue").save(tmp_path / "scene.png")
    model = Image.new("RGBA", (32, 40))
    model.paste("red", (5, 5, 25, 35))
    model.save(tmp_path / "model.png")
    rows = [dict(id=i, background="scene.png", avatar="model.png",
                 lines=["Day", i], crop=[2, 0, 55, 40]) for i in ("01", "02")]
    out = tmp_path / "covers"
    # Use Pillow's bundled font so the test does not depend on OS fonts.
    default = ImageFont.load_default()
    monkeypatch.setattr(ImageFont, "truetype", lambda *args: default)
    cover_pairs.build(rows, tmp_path, "ignored", out)
    manifest = json.loads((out / "covers.json").read_text())
    assert len(manifest) == 4
    for row in manifest:
        with Image.open(out / row["file"]) as image:
            assert list(image.size) == row["size"]
            assert image.size == ((1920, 1080) if "16x9" in row["file"] else (1080, 1920))
            assert image.getpixel((image.width // 2 if image.height > 1080 else 1450,
                                   image.height - 80))[0] > 230
    with pytest.raises(FileExistsError):
        cover_pairs.build(rows, tmp_path, "ignored", out)


@pytest.mark.parametrize("ids", [[], ["../escape"], ["A", "a"]])
def test_unsafe_plan(tmp_path, ids):
    out = tmp_path / "covers"
    with pytest.raises(ValueError):
        cover_pairs.build([dict(id=i, lines=["Hook"]) for i in ids], tmp_path, "", out)
    assert not out.exists()


def test_hook_line_is_red_and_second_line_white():
    canvas = Image.new("RGB", (800, 400), "#202020")
    default = ImageFont.load_default(120)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(ImageFont, "truetype", lambda *args: default)
        cover_pairs.title(canvas, ["HOOK", "second"], "unused", (0, 0, 800, 400))
    colors = {color for _, color in canvas.getcolors(800 * 400)}
    assert (0xEC, 0x1C, 0x24) in colors
    assert (255, 255, 255) in colors
