"""Render KATY404 clip covers (template V3): one 1920x1080 and one 1080x1920 JPG per clip.

    python scripts/katy404_clip_covers.py <job.json> [--only NAME ...] [--out DIR]

Job format and layout rules: skills/katy404-clip-cover-template/SKILL.md.
Needs Pillow with RAQM, numpy and opencv-python-headless. Never overwrites a file.
"""
import argparse
import json
import math
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageStat

YELLOW, INK, RED = (255, 214, 0), (18, 12, 24), (232, 28, 45)
AVATAR, MIC, ART = "avatar_", "avatar-mic_", "illustration_"
# pose -> (file stem after "katy404_", face x, eye y, hair width) on a 400 px wide view of the alpha-cropped PNG
POSES = {
    "soft": (AVATAR + "soft-smile_game-controller_044", 185, 182, 308),
    "heart": (AVATAR + "closed-eyes-smile_hand-heart_041", 210, 192, 314),
    "hh": (AVATAR + "happy-open-mouth_hand-heart-front_040", 200, 203, 315),
    "q48": (AVATAR + "wide-eyes-open-mouth_question-mark-front_048", 185, 180, 262),
    "q49": (AVATAR + "wide-eyes-open-mouth_question-mark-front-wide_049", 180, 200, 282),
    "pq": (AVATAR + "pout_question-mark-front_050", 200, 205, 280),
    "hl": (AVATAR + "half-lidded-pout_question-mark-front_046", 195, 187, 267),
    "hlt": (AVATAR + "half-lidded-pout_question-mark-tilt_047", 220, 191, 266),
    "angry": (ART + "angry-blush_clenched-fists_001", 200, 165, 269),
    "peace": (ART + "smile-blush_double-peace-sign_002", 200, 107, 170),
    "cheek": (ART + "smile-blush_point-at-cheeks_003", 200, 107, 168),
    "neutral": (MIC + "neutral_front-wide_018", 200, 163, 261),
    "shade": (MIC + "shaded-smile_front_019", 205, 170, 240),
    "laughsh": (MIC + "shaded-laugh_closed-eyes_024", 200, 175, 257),
    "sq": (MIC + "squeezed-eyes-laugh_front_026", 188, 176, 255),
    "sqs": (MIC + "squeezed-eyes-smile_front_025", 180, 170, 255),
    "money": (MIC + "wide-eyes-open-mouth_money-symbols-front_028", 190, 170, 245),
    "happy": (MIC + "happy-open-mouth_money-symbols-closeup_030", 197, 175, 240),
    "pout": (MIC + "pout_question-mark-front_039", 215, 200, 270),
    "shock": (MIC + "wide-eyes-open-mouth_question-mark-front_035", 190, 195, 267),
    "wink": (MIC + "wink-open-mouth_question-mark_038", 175, 188, 260),
    "winkp": (MIC + "wink-pout_question-mark_034", 175, 190, 250),
}


def clamp(value, low, high):
    return max(low, min(value, high))


def load_character(folder, pose):
    stem = POSES[pose][0]
    im = Image.open(Path(folder) / f"katy404_{stem}.png").convert("RGBA")
    im = im.crop(im.getchannel("A").point(lambda v: 255 * (v > 20)).getbbox())
    alpha = np.array(im.getchannel("A"))
    count, labels, stats, _ = cv2.connectedComponentsWithStats((alpha > 20).astype(np.uint8), 8)
    keep = np.isin(labels, [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA] > 300])
    im.putalpha(Image.fromarray((alpha * keep).astype(np.uint8)))  # drop stray specks
    return im


def sticker(canvas, src, pose, face_x, eye_y, hair_w, ring=15):
    """Paste the character by face position, with a smooth white outline and a soft shadow."""
    _, fx, ey, hw = POSES[pose]
    unit = src.width / 400
    scale = hair_w / (hw * unit)
    im = src.resize((round(src.width * scale), round(src.height * scale)), Image.LANCZOS)
    x, y = round(face_x - fx * unit * scale), round(eye_y - ey * unit * scale)
    if y + im.height < canvas.height:
        raise ValueError(f"pose {pose}: character does not reach the bottom edge")
    pad = 120
    full = np.zeros((canvas.height + 2 * pad, canvas.width + 2 * pad), np.uint8)
    alpha = np.array(im.getchannel("A"))
    x0, y0 = max(x + pad, 0), max(y + pad, 0)
    x1, y1 = min(x + pad + im.width, full.shape[1]), min(y + pad + im.height, full.shape[0])
    full[y0:y1, x0:x1] = alpha[y0 - y - pad:y1 - y - pad, x0 - x - pad:x1 - x - pad]
    hard = (cv2.GaussianBlur(full, (0, 0), 2.5) > 90).astype(np.uint8)
    dist = cv2.distanceTransform(1 - hard, cv2.DIST_L2, 5)
    edge = np.clip(ring + 0.5 - dist, 0, 1).astype(np.float32)
    edge = (np.clip(cv2.GaussianBlur(edge, (0, 0), 3) * 2.2 - 0.6, 0, 1) * 255).astype(np.uint8)
    shadow = (cv2.GaussianBlur(edge, (0, 0), 20) * 0.75).astype(np.uint8)

    def cut(mask):
        return Image.fromarray(mask[pad:-pad, pad:-pad])

    canvas.paste((0, 0, 0, 255), (0, 0), cut(shadow))
    canvas.paste((255, 255, 255, 255), (0, 0), cut(edge))
    layer = Image.new("RGBA", canvas.size)
    layer.paste(im, (x, y))
    canvas.alpha_composite(layer)


def grade(im):
    im = ImageEnhance.Color(im).enhance(1.3)
    im = ImageEnhance.Contrast(im).enhance(1.12)
    im = ImageEnhance.Brightness(im).enhance(1.1)
    return im.filter(ImageFilter.UnsharpMask(3, 90, 2)).convert("RGBA")


def word(font_path, text, size):
    font = ImageFont.truetype(font_path, size, layout_engine=ImageFont.Layout.RAQM)
    box = font.getbbox(text)
    im = Image.new("RGBA", (box[2] - box[0] + 8, box[3] - box[1] + 8))
    ImageDraw.Draw(im).text((4 - box[0], 4 - box[1]), text, font=font, fill=INK)
    return im.crop(im.getbbox())


def banner(font_path, lines, width, top_size, pad=32):
    """Slanted yellow plates with a red offset copy, the whole block tilted 3.5 degrees."""
    plates = []
    for text in lines:
        im = word(font_path, text, top_size)
        if im.width > width:
            im = word(font_path, text, int(top_size * width / im.width))
        plate = Image.new("RGBA", (im.width + pad * 3, im.height + pad * 2))
        ImageDraw.Draw(plate).polygon(
            [(26, 0), (plate.width, 0), (plate.width - 26, plate.height), (0, plate.height)], fill=YELLOW)
        plate.alpha_composite(im, ((plate.width - im.width) // 2, pad))
        plates.append(plate)
    total_w = max(p.width for p in plates)
    total_h = sum(p.height for p in plates) - 8 * (len(plates) - 1)
    out = Image.new("RGBA", (total_w + 24, total_h + 24))
    y = 0
    for plate in plates:
        x = (total_w - plate.width) // 2
        red = Image.new("RGBA", plate.size, RED + (255,))
        red.putalpha(plate.getchannel("A"))
        out.alpha_composite(red, (x + 22, y + 20))
        out.alpha_composite(plate, (x, y))
        y += plate.height - 8
    out = out.rotate(3.5, expand=True, resample=Image.BICUBIC)
    return out.crop(out.getbbox())


def shade_bottom(canvas, height):
    g = Image.new("L", (1, canvas.height))
    g.putdata([int(150 * max(0, (i - (canvas.height - height)) / height)) for i in range(canvas.height)])
    canvas.paste((0, 0, 0, 255), (0, 0), g.resize(canvas.size))


def burst(size=(1920, 1080)):
    """Background for a clip whose picture is black: a plain colour burst, not a fake game scene."""
    im = Image.new("RGB", size, (58, 36, 120))
    draw = ImageDraw.Draw(im)
    cx, cy = size[0] // 2, size[1] // 2
    for k in range(24):
        a, b = k * math.tau / 24, (k + 0.5) * math.tau / 24
        draw.polygon([(cx, cy), (cx + 3000 * math.cos(a), cy + 3000 * math.sin(a)),
                      (cx + 3000 * math.cos(b), cy + 3000 * math.sin(b))], fill=(120, 64, 190))
    glow = Image.new("L", size, 0)
    ImageDraw.Draw(glow).ellipse([cx - 420, cy - 420, cx + 420, cy + 420], fill=200)
    im.paste((255, 190, 90), (0, 0), glow.filter(ImageFilter.GaussianBlur(180)))
    return im


def load_frame(clip, base):
    frame = clip["frame"]
    if frame == "burst":
        return burst()
    if isinstance(frame, dict):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "frame.png"
            subprocess.run(["ffmpeg", "-v", "error", "-ss", str(frame["time"]), "-i", str(base / frame["video"]),
                            "-frames:v", "1", str(out)], check=True)
            im = Image.open(out).convert("RGB")
    else:
        im = Image.open(base / frame).convert("RGB")
    if max(ImageStat.Stat(im).mean) < 8:
        raise ValueError(f"{clip['name']}: frame is black; check the clip, or use \"frame\": \"burst\"")
    if im.size != (1920, 1080):
        im = im.resize((1920, 1080), Image.LANCZOS)
    if clip.get("inpaint"):  # e.g. a mouse cursor in a still splash
        mask = np.zeros((1080, 1920), np.uint8)
        for x, y, w, h in clip["inpaint"]:
            mask[y:y + h, x:x + w] = 255
        im = Image.fromarray(cv2.inpaint(np.array(im), mask, 5, cv2.INPAINT_TELEA))
    for x, y, w, h in clip.get("redact", []):
        box = (x, y, x + w, y + h)
        im.paste(im.crop(box).filter(ImageFilter.GaussianBlur(22)), box)
    return im


def render(clip, job, base):
    """Return (landscape, portrait) RGB covers."""
    im = load_frame(clip, base)
    pose = clip["pose"]
    char = load_character(base / job["character_dir"], pose)
    font = str(base / job["font"])
    fx, fy = clip.get("focus", (960, 540))
    # limits keep the crop away from the on-stream avatar at the right of the livestream frame
    left, right, ymin, ymax = clip.get("limits", (0, 1920 if clip["frame"] == "burst" else 1440, 0, 1080))

    width = min(clip.get("width", 1100), right - left, round((ymax - ymin) * 16 / 9))
    height = round(width * 9 / 16)
    scale = 1920 / width
    x0 = clamp(round(fx - 600 / scale), left, right - width)
    y0 = clamp(round(fy - 320 / scale), ymin, ymax - height)
    wide = grade(im.crop((x0, y0, x0 + width, y0 + height)).resize((1920, 1080), Image.LANCZOS))
    shade_bottom(wide, 420)
    sticker(wide, char, pose, 1440, 640, 860)
    text = banner(font, clip["lines"], 800, 260)
    wide.alpha_composite(text, (25, 1080 - text.height - 30))

    # portrait: dimmed cover-fit backdrop, then the sharp subject on top, so no black band remains
    bw = round((ymax - ymin) * 9 / 16)
    bx = clamp(fx - bw // 2, left, max(left, right - bw))
    tall = grade(im.crop((bx, ymin, bx + bw, ymax)).resize((1080, 1920), Image.LANCZOS))
    tall = ImageEnhance.Brightness(tall).enhance(0.6)
    fx9, fy9 = clip.get("focus_9x16", (fx, fy))
    zoom = clip.get("zoom", 1.9)
    crop_w = round(1080 / zoom)
    x0 = clamp(round(fx9 - crop_w / 2), left, right - crop_w)
    y0 = clamp(round(fy9 - clip.get("top", 230) / zoom), ymin, max(ymin, ymax - round(1100 / zoom)))
    crop_h = min(round(1920 / zoom), ymax - y0)
    art = grade(im.crop((x0, y0, x0 + crop_w, y0 + crop_h)).resize((1080, round(crop_h * zoom)), Image.LANCZOS))
    if art.height < 1920:
        fade = Image.new("L", (1, art.height))
        fade.putdata([int(255 * min(1, (art.height - n) / 240)) for n in range(art.height)])
        art.putalpha(fade.resize(art.size))
    tall.alpha_composite(art.crop((0, 0, 1080, min(art.height, 1920))), (0, 0))
    shade_bottom(tall, 500)
    sticker(tall, char, pose, 540, 1460, 900)
    text = banner(font, clip.get("lines_9x16", clip["lines"]), 860, 235)
    tall.alpha_composite(text, ((1080 - text.width) // 2, 895 - text.height))
    return wide.convert("RGB"), tall.convert("RGB")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("job", type=Path)
    parser.add_argument("--only", nargs="*", help="clip names to render (samples before a full batch)")
    parser.add_argument("--out", type=Path, help="override the job's out_dir (for samples)")
    args = parser.parse_args(argv)
    job = json.loads(args.job.read_text(encoding="utf-8"))
    base = args.job.resolve().parent
    out = args.out or base / job["out_dir"]
    clips = [c for c in job["clips"] if not args.only or c["name"] in args.only]
    if not clips:
        raise SystemExit("no matching clips in the job")
    suffix = job.get("suffix", "_cover")
    targets = [(c, out / f"{c['name']}{suffix}.jpg", out / f"{c['name']}_9x16{suffix}.jpg") for c in clips]
    for clip, *paths in targets:  # check everything before writing anything
        if not clip.get("privacy_checked"):
            raise SystemExit(f"{clip['name']}: set privacy_checked after blurring player names and chat")
        for path in paths:
            if path.exists():
                raise SystemExit(f"will not overwrite {path}; change \"suffix\" in the job")
    out.mkdir(parents=True, exist_ok=True)
    for clip, *paths in targets:
        for image, path in zip(render(clip, job, base), paths):
            with open(path, "xb") as handle:
                image.save(handle, "JPEG", quality=93, subsampling=0)
            print(path)


if __name__ == "__main__":
    main()
