# Build 16:9 covers (1920x1080) for every KT404 2026-11 timeline, same layout as the approved
# v02-02 landscape cover: game frame bg, Katy404 cutout right, white secondary + big red hook bottom-left.
# Reuses copy/models/frame times from build_shorts.py + manifest_shorts.json.
# Usage: py -3.13 build_land.py [ids...]
import json, subprocess, sys, hashlib
from pathlib import Path
from PIL import Image, ImageEnhance, ImageCms
import build_shorts as B

LW = B.WORK / "land"
LW.mkdir(exist_ok=True)
SM = json.load(open(B.OUT / "manifest_shorts.json", encoding="utf-8"))

HTML = """<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:M;src:url("{font}")}}
html,body{{margin:0;width:1920px;height:1080px;overflow:hidden;background:#000}}
.bg{{position:absolute;inset:0;width:1920px;height:1080px}}
.model{{position:absolute;right:{mr}px;bottom:0;height:{mh}px}}
.t{{position:absolute;left:70px;font-family:M;font-weight:700;paint-order:stroke fill;white-space:nowrap;line-height:1}}
.sec{{bottom:{sb}px;font-size:{ss}px;color:#fff;-webkit-text-stroke:24px #000}}
.hook{{bottom:110px;font-size:{hs}px;color:#EC1C24;-webkit-text-stroke:40px #000}}
</style></head><body>
<img class="bg" src="{bg}"><img class="model" src="{model}">
{secdiv}<div class="t hook">{hook}</div>
</body></html>"""

def bg_for(cid):
    rec = SM[cid]
    src = B.inv[cid[:3]]["file"]
    raw = LW / f"{cid}_raw.png"
    if not raw.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{rec['source_time_s']:.3f}", "-i", src,
                        "-frames:v", "1", str(raw)], check=True)
    im = Image.open(raw).convert("RGB")
    W, H = im.size
    w = B.win[src]
    top = int(w["content_box"]["top"] * H); bot = int(w["content_box"]["bottom"] * H)
    # crop left of the streamer avatar so it never shows twice; keep 16:9, centred vertically in content
    cw = min(W, int((bot - top) * 16 / 9), int(w["avatar_box"]["left"] * W) - 10)
    chh = int(cw * 9 / 16)
    y0 = top + ((bot - top) - chh) // 2
    bg = im.crop((0, y0, cw, y0 + chh)).resize((1920, 1080), Image.LANCZOS)
    bg = ImageEnhance.Brightness(bg).enhance(0.85)
    p = LW / f"{cid}.jpg"
    bg.save(p, quality=92)
    return p

def render(cid):
    sec, hook, key = B.COPY[cid]
    mp = B.stage_model(key)
    mim = Image.open(mp)
    mh = 1050
    mwid = mim.width * mh / mim.height
    mr = -20
    if mwid > 1100:  # wide illustration: full height, centre a ~1000px window, overflow off the right edge
        mh = 1080; mwid = mim.width * mh / mim.height
        mr = -int(mwid - 1000) // 2 - 20; mwid = 1000
    maxw = int(1920 - 70 - mwid * 0.85)
    hs = B.fit(hook, 250, 40, maxw)
    ss = B.fit(sec, 120, 24, maxw) if sec else 0
    sb = 110 + int(hs * 1.14)
    html = HTML.format(font=B.uri(B.FONT), mr=mr, mh=mh, sb=sb, ss=ss, hs=hs, bg=B.uri(bg_for(cid)),
                       model=B.uri(mp), hook=hook, secdiv=f'<div class="t sec">{sec}</div>' if sec else "")
    hp = LW / f"{cid}.html"; hp.write_text(html, encoding="utf-8")
    png = LW / f"{cid}.png"
    subprocess.run([B.CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--allow-file-access-from-files", "--virtual-time-budget=3000", "--window-size=1920,1080",
                    f"--screenshot={png}", hp.as_uri()], check=True, capture_output=True, timeout=120)
    im = Image.open(png).convert("RGB")
    assert im.size == (1920, 1080), im.size
    icc = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    jpg = B.OUT / f"{B.ids[cid]}.jpg"
    im.save(jpg, quality=90, optimize=True, icc_profile=icc)
    return {"timeline": B.ids[cid], "candidate": cid, "file": jpg.name, "hook": hook, "secondary": sec,
            "model": B.MODELS[key], "source": SM[cid].get("source"), "source_time_s": SM[cid].get("source_time_s"),
            "hook_px": hs, "sec_px": ss, "bytes": jpg.stat().st_size,
            "sha256": hashlib.sha256(jpg.read_bytes()).hexdigest()[:16]}

if __name__ == "__main__":
    todo = sys.argv[1:] or [c for c in sorted(B.COPY) if c != "v02-02"]  # v02-02 = approved original
    mf = B.OUT / "manifest_land.json"
    man = json.load(open(mf, encoding="utf-8")) if mf.exists() else {}
    for cid in todo:
        try:
            man[cid] = render(cid); print("OK", cid)
        except Exception as e:
            print("FAIL", cid, repr(e)[:300])
        json.dump(dict(sorted(man.items())), open(mf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
