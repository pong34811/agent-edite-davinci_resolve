# Build 9:16 covers (1080x1920) for every KT404 2026-11 timeline, same layout as the approved
# v02-02 "-short.jpg": game-frame background, Katy404 cutout bottom-centre, white secondary line
# + big red hook (Mitr Bold, black stroke) top-centre.
# Usage: py -3.13 build_shorts.py [ids...]   (stages: frames -> models -> render)
import json, os, re, subprocess, sys, hashlib
from pathlib import Path
from PIL import Image, ImageFilter, ImageEnhance, ImageFont, ImageCms

JOB = Path(r"D:\agent-edite-davinci_resolve\work\highlight\Katy404\2026-11")
OUT = JOB / "covers"
WORK = OUT / "short_build"
PIC = Path(r"G:\My Drive\Projects\Katy404\1.picture")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
FONT = str(OUT / "Mitr-Bold.ttf")
for d in ("bg", "models", "html", "png"):
    (WORK / d).mkdir(parents=True, exist_ok=True)

MODELS = {
    "048": "katy404_avatar_wide-eyes-open-mouth_question-mark-front_048.png",
    "049": "katy404_avatar_wide-eyes-open-mouth_question-mark-front-wide_049.png",
    "050": "katy404_avatar_pout_question-mark-front_050.png",
    "046": "katy404_avatar_half-lidded-pout_question-mark-front_046.png",
    "047": "katy404_avatar_half-lidded-pout_question-mark-tilt_047.png",
    "040": "katy404_avatar_happy-open-mouth_hand-heart-front_040.png",
    "041": "katy404_avatar_closed-eyes-smile_hand-heart_041.png",
    "042": "katy404_avatar_happy-open-mouth_hand-heart-tilt_042.png",
    "044": "katy404_avatar_soft-smile_game-controller_044.png",
    "001": "katy404_illustration_angry-blush_clenched-fists_001.png",
    "002": "katy404_illustration_smile-blush_double-peace-sign_002.png",
    "003": "katy404_illustration_smile-blush_point-at-cheeks_003.png",
    "019": "katy404_avatar-mic_shaded-smile_front_019.png",
    "024": "katy404_avatar-mic_shaded-laugh_closed-eyes_024.png",
    "025": "katy404_avatar-mic_squeezed-eyes-smile_front_025.png",
    "026": "katy404_avatar-mic_squeezed-eyes-laugh_front_026.png",
    "028": "katy404_avatar-mic_wide-eyes-open-mouth_money-symbols-front_028.png",
    "030": "katy404_avatar-mic_happy-open-mouth_money-symbols-closeup_030.png",
    "032": "katy404_avatar-mic_wink-open-mouth_money-symbols_032.png",
    "033": "katy404_avatar-mic_soft-smile_money-symbols_033.png",
    "035": "katy404_avatar-mic_wide-eyes-open-mouth_question-mark-front_035.png",
    "036": "katy404_avatar-mic_pout_question-mark-closeup_036.png",
    "037": "katy404_avatar-mic_wide-eyes-open-mouth_question-mark-front-wide_037.png",
    "038": "katy404_avatar-mic_wink-open-mouth_question-mark_038.png",
    "039": "katy404_avatar-mic_pout_question-mark-front_039.png",
}

# id: (secondary white line, red hook, model key). Text is cut from the timeline title (taken from subs).
COPY = {
    "v01-01": ("เข้าแถวก่อน", "กลับบ้าน", "046"),
    "v01-02": ("อัญเชิญวิเทอร์ 3 ตัว", "ไม่ไหวแล้ว", "048"),
    "v01-03": ("ตื่นสาย เสียงเหมือนเอสเปรสโซ", "10 ช็อต", "025"),
    "v01-04": ("เล่นวาโลจนชิน", "กด B เปิดของ", "038"),
    "v02-01": ("ลืมเปิดไมค์", "เทคสอง!", "026"),
    "v02-02": ("เก่งเกินต้านว่ะ", "หนีไม่รอด", "048"),
    "v02-03": ("กดปุ๊บ", "แคนเซิลเลย", "050"),
    "v02-04": ("จุดจบของ", "คนหิว", "049"),
    "v03-01": ("เกิร์ตบูม", "เฟิร์สบลัด", "040"),
    "v03-02": ("สกอร์ 12.2", "ไม่ได้ MVP", "046"),
    "v03-03": ("ตามทางแม่ สวย", "ช่วยด้วย!", "035"),
    "v03-04": ("จะลั่น", "วงการเกม", "002"),
    "v04-01": ("ซื้อคอมใหม่", "หมดไปสี่หมื่น", "028"),
    "v04-02": ("มังกรฟ้าผ่าสีแดง", "สวยมาก!", "040"),
    "v04-03": ("โดนมอนข้างทาง", "ตอนรีโหลด", "001"),
    "v04-04": ("จบเนื้อเรื่อง ซื้อราคาเต็ม", "1,600", "033"),
    "v05-01": ("ชื่อท่า KOF", "จำไม่ได้", "036"),
    "v05-02": ("ฉันไม่ใช่อาร์เชอร์", "ฉันคือโจร", "019"),
    "v05-03": ("บอสเกิดแล้ว ทำไม", "เลือดลดทุกชั้น", "049"),
    "v05-04": ("ไปจับ", "ใบดำใบแดง", "039"),
    "v06-01": ("เล่นหลายคน", "หาตัวเองไม่เจอ", "047"),
    "v06-02": ("กองเชียร์บังจอ", "บอสไม่ยอมตาย", "001"),
    "v06-03": ("วิ่งหนีจน", "รอด!", "041"),
    "v06-04": ("ขนมปัง", "แปลงร่าง!", "049"),
    "v07-01": ("พูดชื่อปุ๊บ", "โดนแย่งปั๊บ", "050"),
    "v07-02": ("เพื่อน", "ไฟต์สวย!", "044"),
    "v07-03": ("ตายฟรีเพราะป่า", "แค้นมาก!", "001"),
    "v07-04": ("หลบต้นไม้", "ยิงไม่โดนเหรอ", "019"),
    "v08-01": ("ใช้แอปอะไร", "เป็น VTuber", "038"),
    "v08-02": ("บทจะตึง", "ก็ตึง!", "024"),
    "v08-03": ("เราทำบาปทำกรรม", "อะไรไว้", "046"),
    "v08-04": ("ไลฟ์แบบโจร", "ไม่มีตาราง", "032"),
    "v09-01": ("ไม่ตายไม่แจกก็พอ", "หัวก้อย", "037"),
    "v09-02": ("ทีมเรา", "ทำอะไรไม่ได้", "046"),
    "v09-03": ("เจอคนไทยแต่", "เปลี่ยนภาษาไม่ได้", "048"),
    "v09-04": ("แพ้ห้าตาติด", "ขอไปนอน", "047"),
    "v10-01": ("สตัน 1 วิ", "ติดนาน 1 นาที", "050"),
    "v10-02": ("เดินไม่ได้แล้ว", "ชีวิต", "035"),
    "v10-03": ("ชอบมันลูก", "ฟ้าแสนโวลต์", "040"),
    "v10-04": ("สละชีพได้", "แต่อย่าตาย", "042"),
    "v11-01": ("ระวัง!", "ตัวกินหัว", "049"),
    "v11-02": ("", "ลืมซื้อยา!", "036"),
    "v11-03": ("ร้านล่าง 11 บาท", "ซื้อ 18 ทำไม", "030"),
    "v11-04": ("เทอร์มิเนเตอร์", "T-800", "019"),
    "v12-01": ("มอนที่เลวที่สุด", "ไม่ตีผม", "047"),
    "v12-02": ("คนเริ่มต้นต้องเป็น", "คนจบเอง", "044"),
    "v12-03": ("คนดูหาว่าเป็น", "แฟนบอย", "003"),
    "v12-04": ("บ้านคือ", "supply chain", "019"),
    "v13-01": ("ไก่ตัวเดียว", "ล่าเป็นชั่วโมง", "050"),
    "v13-02": ("EXP ที่ฟาร์มมา", "หายไป 1 ใน 3", "037"),
    "v13-03": ("มอนไม่สน", "ความสูง", "049"),
    "v13-04": ("บัตรหมด เจอชุดไทย", "ลอยกระทง", "040"),
    "v14-01": ("หาเรื่องมาโม้", "จอดำ!", "035"),
    "v14-02": ("เมื่อวาน", "ซึมมาก", "046"),
    "v14-03": ("ลักกี้ออก", "รวยแล้ว!", "028"),
    "v14-04": ("ลักกี้คือ", "ลักขโมย", "024"),
}

BG_OVERRIDE = {"v07-02": (3651.48, "game capture black for the whole clip; champ-select frame of the same match, 2 min before clip")}

def load(p):
    return json.load(open(p, encoding="utf-8"))

plan = {e["candidate"]: e for e in load(JOB / "timeline_plan.json")}
ids = {e["candidate"]: e["name"] for e in load(JOB / "timeline_ids.json")}
inv = {e["source_id"]: e for e in load(JOB / "inventory.json")}
win = load(JOB / "edit" / "windows.json")

def srt_cues(cid):
    p = JOB / "edit" / "subs_final" / f"{cid}.srt"
    if not p.exists():
        return []
    txt = p.read_text(encoding="utf-8-sig")
    out = []
    for b in re.split(r"\r?\n\r?\n", txt.strip()):
        ls = b.splitlines()
        if len(ls) >= 3 and "-->" in ls[1]:
            h, m, s = ls[1].split("-->")[0].strip().replace(",", ".").split(":")
            out.append((int(h) * 3600 + int(m) * 60 + float(s), " ".join(ls[2:])))
    return out

def pick_time(cid, hook, sec):
    cues = srt_cues(cid)
    for key in (hook, sec):
        k = re.sub(r"[!\s]", "", key)
        if not k:
            continue
        for t, line in cues:
            if k[:6] and k[:6] in line.replace(" ", ""):
                return t, f"subs_final cue @{t:.1f}s: {line}"
    ci = plan[cid]["clip_infos"][0]
    fps = inv[cid[:3]]["fps"]
    t = (ci["end_frame"] - ci["start_frame"]) / fps * 0.5
    return t, "no matching cue; mid-clip"

def stage_frames(cid):
    sec, hook, _ = COPY[cid]
    t, why = pick_time(cid, hook, sec)
    src = inv[cid[:3]]["file"]
    fps = inv[cid[:3]]["fps"]
    ci = plan[cid]["clip_infos"][0]
    ts = ci["start_frame"] / fps + t
    raw = WORK / "bg" / f"{cid}_raw.png"
    if cid in BG_OVERRIDE:  # whole clip is a black capture: use nearest real frame of the same match
        ts, why = BG_OVERRIDE[cid]; t = ts - ci["start_frame"] / fps; raw = WORK / "bg" / f"{cid}_override.png"
    if not raw.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ts:.3f}", "-i", src, "-frames:v", "1", str(raw)], check=True)
    w = win[src]
    def crop_of(path):
        im = Image.open(path).convert("RGB")
        W, H = im.size
        top = int(w["content_box"]["top"] * H); bot = int(w["content_box"]["bottom"] * H)
        cw = int((bot - top) * 9 / 16)
        av_left = int(w["avatar_box"]["left"] * W)
        cx = int(min(0.42 * W, av_left - cw / 2 - 20))
        x0 = max(0, cx - cw // 2)
        return im.crop((x0, top, x0 + cw, bot)), [x0, top, x0 + cw, bot]
    crop, box = crop_of(raw)
    if sum(crop.convert("L").resize((32, 32)).getdata()) / 1024 < 12:  # black/loading frame -> try others
        dur = (ci["end_frame"] - ci["start_frame"]) / fps
        best = (crop, box, ts)
        for frac in (0.25, 0.5, 0.75, 0.1, 0.9):
            ts2 = ci["start_frame"] / fps + dur * frac
            alt = WORK / "bg" / f"{cid}_alt{int(frac*100)}.png"
            if not alt.exists():
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ts2:.3f}", "-i", src, "-frames:v", "1", str(alt)], check=True)
            c2, b2 = crop_of(alt)
            if sum(c2.convert("L").resize((32, 32)).getdata()) / 1024 >= 25:
                best = (c2, b2, ts2); why += f" -> too dark, used clip {frac:.0%}"; t = ts2 - ci["start_frame"] / fps
                break
        crop, box, ts = best
    bg = crop.resize((1080, 1920), Image.LANCZOS)
    bg = ImageEnhance.Brightness(bg).enhance(0.8)
    bg.save(WORK / "bg" / f"{cid}.jpg", quality=92)
    return {"source": os.path.basename(src), "source_time_s": round(ts, 2), "clip_time_s": round(t, 2),
            "crop_px": box, "frame_reason": why}

def stage_model(key):
    out = WORK / "models" / f"{key}.png"
    if out.exists():
        return out
    im = Image.open(PIC / MODELS[key]).convert("RGBA")
    im = im.crop(im.getchannel("A").getbbox())
    if im.height < 2000:
        s = 2160 / im.height
        im = im.resize((round(im.width * s), 2160), Image.LANCZOS)
    pad = 60
    can = Image.new("RGBA", (im.width + 2 * pad, im.height + pad), (0, 0, 0, 0))
    can.paste(im, (pad, pad), im)
    a = can.getchannel("A").point(lambda v: 255 if v > 40 else 0)
    ring = a.filter(ImageFilter.MaxFilter(25)).filter(ImageFilter.GaussianBlur(1.2))
    shadow = a.filter(ImageFilter.MaxFilter(25)).filter(ImageFilter.GaussianBlur(18))
    res = Image.new("RGBA", can.size, (0, 0, 0, 0))
    sh = Image.new("RGBA", can.size, (0, 0, 0, 255)); sh.putalpha(shadow.point(lambda v: int(v * 0.55)))
    res.alpha_composite(sh)
    wh = Image.new("RGBA", can.size, (255, 255, 255, 255)); wh.putalpha(ring)
    res.alpha_composite(wh)
    res.alpha_composite(can)
    res.save(out)
    return out

def fit(text, size, stroke, maxw=1010):
    f = ImageFont.truetype(FONT, size)
    while size > 60 and f.getlength(text) + stroke > maxw:
        size -= 4
        f = ImageFont.truetype(FONT, size)
    return size

HTML = """<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:M;src:url("{font}")}}
html,body{{margin:0;width:1080px;height:1920px;overflow:hidden;background:#000}}
.bg{{position:absolute;inset:0;width:1080px;height:1920px}}
.model{{position:absolute;left:50%;transform:translateX(-50%);bottom:0;width:{mw}px}}
.t{{position:absolute;left:0;right:0;text-align:center;font-family:M;font-weight:700;paint-order:stroke fill;white-space:nowrap;line-height:1}}
.sec{{top:250px;font-size:{ss}px;color:#fff;-webkit-text-stroke:22px #000}}
.hook{{top:{ht}px;font-size:{hs}px;color:#EC1C24;-webkit-text-stroke:34px #000}}
</style></head><body>
<img class="bg" src="{bg}"><img class="model" src="{model}">
{secdiv}<div class="t hook">{hook}</div>
</body></html>"""

def uri(p):
    return Path(p).as_uri()

def stage_render(cid):
    sec, hook, key = COPY[cid]
    mp = stage_model(key)
    mim = Image.open(mp)
    mw = 1040
    # keep model face above the bottom-25% UI and below the hook: cap height at ~1250px
    if mim.height * mw / mim.width > 1250:
        mw = int(1250 * mim.width / mim.height)
    if mim.height * mw / mim.width < 1000:  # wide illustrations: enlarge, let sides overflow
        mw = int(1080 * mim.width / mim.height)
    ss = fit(sec, 110, 22) if sec else 0
    hs = fit(hook, 210, 34)
    ht = 420 if sec else 300
    html = HTML.format(font=uri(FONT), mw=mw, ss=ss, hs=hs, ht=ht, bg=uri(WORK / "bg" / f"{cid}.jpg"),
                       model=uri(mp), hook=hook,
                       secdiv=f'<div class="t sec">{sec}</div>' if sec else "")
    hp = WORK / "html" / f"{cid}.html"
    hp.write_text(html, encoding="utf-8")
    png = WORK / "png" / f"{cid}.png"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--allow-file-access-from-files", "--virtual-time-budget=3000", "--window-size=1080,1920",
                    f"--screenshot={png}", hp.as_uri()], check=True, capture_output=True, timeout=120)
    im = Image.open(png).convert("RGB")
    assert im.size == (1080, 1920), im.size
    icc = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    jpg = OUT / f"{ids[cid]}-short.jpg"
    im.save(jpg, quality=90, optimize=True, icc_profile=icc)
    return {"file": jpg.name, "model": MODELS[key], "hook": hook, "secondary": sec, "hook_px": hs, "sec_px": ss,
            "bytes": jpg.stat().st_size, "sha256": hashlib.sha256(jpg.read_bytes()).hexdigest()[:16]}

if __name__ == "__main__":
    todo = sys.argv[1:] or [c for c in sorted(COPY) if c != "v02-02"]  # v02-02 = approved original, keep
    mf = OUT / "manifest_shorts.json"
    man = load(mf) if mf.exists() else {}
    for cid in todo:
        try:
            rec = {"timeline": ids[cid] + "_9x16", "candidate": cid}
            rec.update(stage_frames(cid))
            rec.update(stage_render(cid))
            man[cid] = rec
            print("OK", cid, rec["file"], rec["frame_reason"][:60])
        except Exception as e:
            print("FAIL", cid, repr(e)[:300])
        json.dump(man, open(mf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
