"""Offline Thai ASR with character-level timing (read-only on media).

Writes <out>.json: segments + per-word spans built per thai-subtitles-resolve §2:
join Whisper tokens, spread time across characters, tokenize with pythainlp newmm,
drop foreign-script glyphs together with their time span.

Usage: python scripts/asr_words_th.py <wav> <out.json> [--model large-v3-turbo]
       [--compute-type int8_float16]   less GPU memory (about half of float16)
       [--window 40 52 --window 70 80 --beam-size 8 --no-vad]   re-transcribe only these
       ranges in one model load; times stay absolute
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import unicodedata


def _register_cuda():
    import site
    from pathlib import Path
    for root in site.getsitepackages():  # pip nvidia-cublas-cu12 / nvidia-cudnn-cu12 wheels
        for b in (Path(root) / "nvidia").glob("*/bin"):
            os.add_dll_directory(str(b))
            os.environ["PATH"] = str(b) + os.pathsep + os.environ["PATH"]
    try:
        import torch
        lib = os.path.join(os.path.dirname(torch.__file__), "lib")
        os.add_dll_directory(lib)
        os.environ["PATH"] = lib + os.pathsep + os.environ["PATH"]
    except Exception:
        pass


FOREIGN = re.compile(r"[぀-ヿ一-鿿가-힯Ѐ-ӿ؀-ۿऀ-ॿ]")


def join_sara_am(chars):
    """Whisper often writes sara am as nikhahit + aa; merge the pair so newmm sees real words."""
    out = []
    for ch, start, end in chars:
        if ch == "\u0e32" and out and out[-1][0] == "\u0e4d":
            out[-1] = ("\u0e33", out[-1][1], end)
        else:
            out.append((ch, start, end))
    return out


THAI = re.compile(r"[\u0e00-\u0e7f]")


def drop_thai_spaces(chars):
    """Remove spaces between Thai characters: Whisper adds them and they split compound words."""
    out = []
    for i, item in enumerate(chars):
        if item[0].isspace():
            before = next((c[0] for c in reversed(out) if not c[0].isspace()), "")
            after = next((c[0] for c in chars[i + 1:] if not c[0].isspace()), "")
            if THAI.match(before) and THAI.match(after):
                continue
        out.append(item)
    return out


def build_words(segments):
    from pythainlp.tokenize import word_tokenize
    out = []
    for seg in segments:
        chars = []  # (char, start, end)
        for w in seg["words"]:
            tok = w["word"]
            n = max(len(tok), 1)
            span = (w["end"] - w["start"]) / n
            for i, ch in enumerate(tok):
                chars.append((ch, w["start"] + i * span, w["start"] + (i + 1) * span))
        chars = join_sara_am(drop_thai_spaces([c for c in chars if not FOREIGN.match(c[0])]))
        text = "".join(c[0] for c in chars)
        pos = 0
        for tok in word_tokenize(text, engine="newmm", keep_whitespace=False):
            idx = text.find(tok, pos)
            if idx < 0:
                continue
            pos = idx + len(tok)
            out.append({"w": tok, "s": chars[idx][1], "e": chars[pos - 1][2], "seg": seg["id"]})
    return out


def load_audio(path):
    """16 kHz mono 16-bit WAV -> float32 array; other inputs go to faster-whisper as a path.

    faster-whisper 1.2.1 passes ``metadata_errors`` to ``av.open``, which PyAV 19 rejects,
    so decoding the WAV here keeps ASR working without pinning PyAV.
    """
    import wave
    if not str(path).lower().endswith(".wav"):
        return path
    import numpy as np
    with wave.open(str(path), "rb") as w:
        if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (16000, 1, 2):
            raise ValueError("expected 16 kHz mono 16-bit WAV (ffmpeg -ac 1 -ar 16000)")
        pcm = w.readframes(w.getnframes())
    return np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0


def cut_window(audio, window, rate=16000):
    """(samples of [start, end) seconds, offset to add to times); no window = whole audio."""
    if window is None:
        return audio, 0.0
    start, end = window
    if isinstance(audio, str):
        raise ValueError("--window needs a 16 kHz mono WAV")
    if not 0 <= start < end or start * rate >= len(audio):
        raise ValueError("window %.2f-%.2f s is outside the audio" % (start, end))
    return audio[int(start * rate):int(end * rate)], float(start)


def transcribe_parts(model, parts, args):
    """Yield (segment, time offset, info) for each audio part."""
    for part, offset in parts:
        it, info = model.transcribe(
            part, language="th", word_timestamps=True, beam_size=args.beam_size,
            temperature=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0], condition_on_previous_text=False,
            vad_filter=not args.no_vad,
            vad_parameters=None if args.no_vad else
            {"min_silence_duration_ms": args.vad_silence_ms, "speech_pad_ms": 200})
        for s in it:
            yield s, offset, info


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("wav")
    ap.add_argument("out")
    ap.add_argument("--model", default="large-v3-turbo")
    ap.add_argument("--no-vad", action="store_true",
                    help="decode the whole file; use when VAD drops real speech (quiet or music-covered talk)")
    ap.add_argument("--vad-silence-ms", type=int, default=400)
    ap.add_argument("--device", choices=("cuda", "cpu"), default="cuda",
                    help="cpu runs int8; use it when a game or OBS holds the GPU memory")
    ap.add_argument("--compute-type", default="float16", help="CUDA only: float16 or int8_float16")
    ap.add_argument("--beam-size", type=int, default=5)
    ap.add_argument("--window", type=float, nargs=2, metavar=("START", "END"), action="append",
                    help="transcribe only this range in seconds; repeat for more ranges")
    args = ap.parse_args(argv)
    audio = load_audio(args.wav)
    parts = [cut_window(audio, w) for w in args.window or [None]]
    began = time.monotonic()
    _register_cuda()
    from faster_whisper import WhisperModel
    print("imports done %.1fs" % (time.monotonic() - began), file=sys.stderr, flush=True)
    model = None
    if args.device == "cuda":
        try:
            model = WhisperModel(args.model, device="cuda", compute_type=args.compute_type)
        except Exception as exc:  # explicit, measured CPU fallback
            print("CUDA load failed (%s); CPU int8" % exc, file=sys.stderr)
    if model is None:
        model = WhisperModel(args.model, device="cpu", compute_type="int8")
    print("%s ready on %s/%s %.1fs" % (args.model, model.model.device, model.model.compute_type,
                                       time.monotonic() - began), file=sys.stderr, flush=True)
    segs, duration = [], 0.0
    for s, offset, info in transcribe_parts(model, parts, args):
        duration = max(duration, offset + info.duration)
        segs.append({"id": len(segs), "start": s.start + offset, "end": s.end + offset, "text": s.text.replace("\u0e4d\u0e32", "\u0e33"),
                     "avg_logprob": s.avg_logprob,
                     "words": [{"word": w.word, "start": w.start + offset, "end": w.end + offset, "p": w.probability}
                               for w in (s.words or [])]})
        print("%.1fs: audio %.1f/%.1fs" % (time.monotonic() - began, s.end + offset, offset + info.duration),
              file=sys.stderr, flush=True)
    words = build_words(segs)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({"model": args.model, "duration": duration, "windows": args.window, "segments": segs, "words": words},
                  f, ensure_ascii=False, indent=1)
    print("%d segments, %d words" % (len(segs), len(words)))
    for s in segs:
        print("[%6.2f-%6.2f lp=%.2f] %s" % (s["start"], s["end"], s["avg_logprob"], s["text"]))


if __name__ == "__main__":
    main()
