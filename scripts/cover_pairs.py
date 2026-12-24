"""Compose paired still covers from a UTF-8 JSON list. No Resolve session needed."""
import argparse
import json
from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFont, ImageOps, features


def title(canvas, lines, font, box):
    x, y, width, height = box
    draw = ImageDraw.Draw(canvas)
    for size in range(height // len(lines), 47, -4):
        face = ImageFont.truetype(str(font), size)
        stroke = max(3, size // 15)
        boxes = [draw.textbbox((0, 0), s, font=face, stroke_width=stroke) for s in lines]
        total = sum(b - t + stroke for l, t, r, b in boxes)
        if total <= height and all(r - l <= width for l, t, r, b in boxes):
            break
    else:
        raise ValueError("Shorten the title or split it across two lines")
    y += (height - total) // 2
    for line, (l, t, r, b), fill in zip(lines, boxes, ("#ffdb42", "white")):
        pos = (x + (width - r - l) // 2, y - t)
        draw.text(pos, line, font=face, fill=fill, stroke_width=stroke, stroke_fill="#151124")
        y += b - t + stroke


def compose(bg, avatar, lines, font, vertical):
    size = (1080, 1920) if vertical else (1920, 1080)
    picture = ImageOps.fit(bg, size, Image.Resampling.LANCZOS)
    shade = Image.linear_gradient("L").resize(size)
    if not vertical:
        shade = shade.transpose(Image.Transpose.TRANSPOSE).resize(size)
    picture = Image.composite(Image.new("RGB", size, "#14102d"), picture,
                              shade.point(lambda p: max(0, 180 - p * 1.45)))
    model = ImageOps.contain(avatar, (850, 1000) if vertical else (900, 1040),
                             Image.Resampling.LANCZOS)
    center = 515 if vertical else 1450
    picture.paste(model, (center - model.width // 2, size[1] - model.height), model)
    title(picture, lines, font, (165, 140, 750, 475) if vertical else (65, 170, 900, 690))
    return picture


def build(rows, root, font, out):
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty list")
    seen = set()
    for row in rows:
        key, lines = row["id"], row["lines"]
        if not re.fullmatch(r"[A-Za-z0-9_-]+", key) or key.lower() in seen:
            raise ValueError(f"Unsafe or duplicate id: {key}")
        seen.add(key.lower())
        if not isinstance(lines, list) or not 1 <= len(lines) <= 2 or any(
                not isinstance(s, str) or not s.strip() or len(s.splitlines()) != 1 for s in lines):
            raise ValueError("Use one or two nonempty title lines")
        if re.search(r"[\u0e00-\u0e7f]", "".join(lines)) and not features.check("raqm"):
            raise RuntimeError("Thai titles require Pillow with RAQM")
    out.mkdir(parents=True, exist_ok=False)
    manifest = []
    for row in rows:
        with Image.open(root / row["background"]) as src:
            bg = ImageOps.exif_transpose(src).convert("RGB")
        if "crop" in row:
            l, t, r, b = row["crop"]
            if not (0 <= l < r <= bg.width and 0 <= t < b <= bg.height):
                raise ValueError("Crop outside background")
            bg = bg.crop((l, t, r, b))
        with Image.open(root / row["avatar"]) as src:
            avatar = src.convert("RGBA")
        alpha = avatar.getchannel("A")
        if alpha.getextrema() != (0, 255):
            raise ValueError("Use an avatar with transparent margins and opaque artwork")
        avatar = avatar.crop(alpha.getbbox())
        for aspect in ("16x9", "9x16"):
            picture = compose(bg, avatar, row["lines"], font, aspect == "9x16")
            path = out / f"{row['id']}_{aspect}.jpg"
            picture.save(path, quality=94, subsampling=0)
            with Image.open(path) as check:
                check.load()
                if check.size != picture.size:
                    raise ValueError(path)
            manifest.append(dict(row, file=path.name, size=picture.size, bytes=path.stat().st_size))
    (out / "covers.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--font", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    build(json.loads(args.plan.read_text(encoding="utf-8-sig")), args.plan.parent, args.font, args.out)
