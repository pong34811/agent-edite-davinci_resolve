"""Read-only QC of a rendered tighten edit against its source and cut plan.

usage: qc_cut_joins.py SOURCE RENDER PLAN.json OUTDIR [FPS]

PLAN.json holds {"keep": [[start_frame, end_frame_exclusive], ...]} in source frames.
FPS (default 60) must divide 48000. Writes joins.json and joins_N.png into OUTDIR.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

SR = 48000
W, H = 192, 108


def pipe(args):
    return subprocess.run(["ffmpeg", "-v", "error", *args], capture_output=True, check=True).stdout


def audio(path):
    raw = pipe(["-i", path, "-map", "0:a:0", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"])
    return np.frombuffer(raw, np.float32)


def video(path):
    raw = pipe(["-i", path, "-map", "0:v:0", "-vf", f"scale={W}:{H},format=gray", "-fps_mode",
                "passthrough", "-f", "rawvideo", "-"])
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W)


def db(x):
    return float(20 * np.log10(np.sqrt(np.mean(np.square(x, dtype=np.float64))) + 1e-9)) if len(x) else -180.0


def best_lag(expected, got, center, half=SR // 4, reach=4800):
    """Lag (samples, + = render is late) and normalised correlation around `center`."""
    a = expected[center - half:center + half].astype(np.float64)
    b = got[center - half - reach:center + half + reach].astype(np.float64)
    if len(b) < len(a) + 2 * reach or not a.any():
        return None, None
    n = len(a) + len(b)
    xc = np.fft.irfft(np.fft.rfft(b, n) * np.conj(np.fft.rfft(a, n)), n)[:2 * reach + 1]
    energy = np.convolve(b * b, np.ones(len(a)), "valid")
    score = xc / np.sqrt(np.maximum(energy, 1e-12) * np.dot(a, a))
    i = int(np.argmax(score))
    return i - reach, float(score[i])


def main(source, render, plan_path, outdir, fps=60):
    from PIL import Image, ImageDraw

    fps = int(fps)
    if SR % fps:
        raise SystemExit(f"fps {fps} does not divide {SR}")
    spf = SR // fps
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    keep = plan["keep"]
    src_a, ren_a = audio(source), audio(render)
    expected = np.concatenate([src_a[s * spf:e * spf] for s, e in keep])
    src_v, ren_v = video(source), video(render)
    frame_map = np.concatenate([np.arange(s, e) for s, e in keep])

    summary = {"expected_frames": len(frame_map), "render_frames": len(ren_v),
               "expected_samples": len(expected), "render_samples": len(ren_a)}
    n = min(len(frame_map), len(ren_v))
    err = np.array([np.abs(ren_v[k].astype(np.int16) - src_v[frame_map[k]]).mean() for k in range(n)])
    summary["video_err_mean"] = float(err.mean())
    summary["video_err_max"] = float(err.max())
    summary["video_err_max_frame"] = int(err.argmax())
    summary["black_frames"] = int((ren_v[:n].reshape(n, -1).mean(1) < 8).sum())

    joins, sheet = [], []
    record = 0
    for i, ((s0, e0), (s1, _)) in enumerate(zip(keep, keep[1:]), 1):
        record += e0 - s0
        c = record * spf
        lag_l, cor_l = best_lag(expected, ren_a, c - SR // 2)
        lag_r, cor_r = best_lag(expected, ren_a, c + SR // 2)
        near = ren_a[c - 240:c + 240]
        around = np.abs(np.diff(ren_a[c - SR // 2:c + SR // 2]))
        step = float(np.abs(np.diff(near)).max())
        # picture alignment: which source offset best matches the frames around the join
        offsets = []
        for k in range(record - 6, record + 6):
            f = frame_map[k]
            diffs = {o: np.abs(ren_v[k].astype(np.int16) - src_v[f + o]).mean()
                     for o in range(-3, 4) if 0 <= f + o < len(src_v)}
            best = min(diffs, key=diffs.get)
            offsets.append(int(best) if diffs[0] - diffs[best] > 0.3 else 0)
        motion = np.abs(np.diff(ren_v[record - 30:record + 30].astype(np.int16), axis=0)).mean((1, 2))
        jump = float(motion[29])
        usual = float(np.percentile(np.delete(motion, 29), 95))
        joins.append({
            "join": i, "record_frame": record, "seconds": round(record / fps, 3),
            "source_removed": [e0 / fps, s1 / fps],
            "lag_before": lag_l, "lag_after": lag_r, "corr_before": cor_l, "corr_after": cor_r,
            "video_offsets": sorted(set(offsets)),
            "rms_out_30ms": db(ren_a[c - 1440:c]), "rms_in_30ms": db(ren_a[c:c + 1440]),
            "src_cut_out_20ms": db(src_a[e0 * spf - 960:e0 * spf + 960]),
            "src_cut_in_20ms": db(src_a[s1 * spf - 960:s1 * spf + 960]),
            "removed_peak_db": max(db(src_a[x:x + 960]) for x in range(e0 * spf, s1 * spf - 959, 480)),
            "step": step, "step_vs_p999": step / (float(np.percentile(around, 99.9)) + 1e-9),
            "jump": jump, "jump_vs_p95": jump / (usual + 1e-9),
        })
        row = Image.new("RGB", (W * 4, H + 14), "black")
        for x, k in enumerate((record - 2, record - 1, record, record + 1)):
            row.paste(Image.fromarray(ren_v[k]), (x * W, 14))
        ImageDraw.Draw(row).text((2, 1), f"#{i}  {record // fps // 60}:{record / fps % 60:05.2f}  "
                                         f"diff {jump:.1f}   (2 before | 2 after)", fill="yellow")
        ImageDraw.Draw(row).line([(W * 2, 0), (W * 2, H + 14)], fill="red", width=3)
        sheet.append(row)

    for p in range(0, len(sheet), 8):
        rows = sheet[p:p + 8]
        page = Image.new("RGB", (W * 4, (H + 14) * len(rows)))
        for y, row in enumerate(rows):
            page.paste(row, (0, y * (H + 14)))
        page.save(out / f"joins_{p // 8 + 1}.png")
    (out / "joins.json").write_text(json.dumps({"summary": summary, "joins": joins}, indent=1), encoding="utf-8")
    print(json.dumps(summary))
    for j in joins:
        print("{join:>2} {seconds:7.2f} lag {lag_before}/{lag_after} cor {corr_before:.3f}/{corr_after:.3f} "
              "voff {video_offsets} rms {rms_out_30ms:.0f}/{rms_in_30ms:.0f} src {src_cut_out_20ms:.0f}/"
              "{src_cut_in_20ms:.0f} rm {removed_peak_db:.0f} step {step:.4f}x{step_vs_p999:.1f} "
              "jump {jump:.1f}x{jump_vs_p95:.1f}".format(**j))


if __name__ == "__main__":
    main(*sys.argv[1:6])
