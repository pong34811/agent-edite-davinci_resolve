"""6-frame (3x2) contact sheet per time range; PyAV fast-path with ffmpeg input-seek fallback, 320x180 tiles with timestamp burned in."""
import io, json, pathlib, subprocess
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
import config

try:
    import av  # type: ignore
except ImportError:
    av = None

TW, TH = 320, 180

def _hms(s: float) -> str:
    s = int(s); return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"

def _frame(src: pathlib.Path, t: float) -> Image.Image:
    p = subprocess.run([config.FFMPEG, "-v", "error", "-ss", f"{t:.2f}", "-i", str(src), "-frames:v", "1",
                        "-vf", f"scale={TW}:{TH}", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    return Image.open(io.BytesIO(p.stdout)).convert("RGB") if p.stdout else Image.new("RGB", (TW, TH), "black")

def _frames_pyav(src: pathlib.Path, times: list[float]) -> list[Image.Image] | None:
    if av is None:
        return None
    try:
        tiles: list[Image.Image] = []
        with av.open(str(src)) as container:
            if not container.streams.video:
                return None
            stream = container.streams.video[0]
            stream.cctx.thread_type = "AUTO"
            tb = float(stream.time_base)
            for t in times:
                # Match ffmpeg's `-ss f"{t:.2f}"` rounding so frame selection aligns.
                t_seek = float(f"{t:.2f}")
                container.seek(int(t_seek / tb), backward=True, stream=stream)
                chosen = None
                for frame in container.decode(stream):
                    if frame.time is None:
                        continue
                    if frame.time >= t_seek - 1e-4:
                        chosen = frame
                        break
                    chosen = frame
                if chosen is None:
                    return None
                tiles.append(chosen.reformat(width=TW, height=TH, format="rgb24").to_image())
        return tiles
    except Exception:
        return None

def make_from_file(src, start_s: float, end_s: float, out: pathlib.Path, n: int = 6) -> pathlib.Path:
    src = pathlib.Path(src); out = pathlib.Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    times = [start_s + (end_s - start_s) * (i + 0.5) / n for i in range(n)]
    tiles = _frames_pyav(src, times)
    if tiles is None or len(tiles) != n:
        tiles = [_frame(src, t) for t in times]
    sheet = Image.new("RGB", (TW * 3, TH * 2))
    for i, (t, tile) in enumerate(zip(times, tiles)):
        ImageDraw.Draw(tile).text((4, 4), _hms(t), fill="yellow")
        sheet.paste(tile, ((i % 3) * TW, (i // 3) * TH))
    sheet.save(out, quality=80)
    return out

def make(source_id: str, start_s: float, end_s: float, n: int = 6) -> pathlib.Path:
    inv = {r["source_id"]: r for r in json.loads((config.WORK_DIR / "inventory.json").read_text(encoding="utf-8"))}
    out = config.WORK_DIR / "frames" / f"{source_id}_{int(start_s):06d}.jpg"
    return out if out.exists() else make_from_file(inv[source_id]["file"], start_s, end_s, out, n)

def run_all() -> None:
    jobs = []
    for sc in sorted((config.WORK_DIR / "scores").glob("*.top.json")):
        sid = sc.name.split(".")[0]
        jobs += [(sid, w[0], w[1]) for w in json.loads(sc.read_text(encoding="utf-8"))]
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda j: make(*j), jobs))
    print(len(jobs), "sheets", flush=True)
