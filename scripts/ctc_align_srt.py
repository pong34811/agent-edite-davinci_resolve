"""Check and retime a Thai SRT against its audio with CTC forced alignment + 10 ms RMS (offline).

The wav2vec2 Thai CTC model is independent of Whisper, so it does two jobs on the CUT timeline's
16 kHz mono WAV: it finds when each cue is really spoken, and it compares the cue text with what
it heard there. Words spoken between cues but missing from the text are listed, never absorbed.
Nothing is uploaded, no media is modified and cue text is never edited.

Usage: python scripts/ctc_align_srt.py cut.wav draft.srt [--out synced.srt] [--report sync.json]
       [--spoken spoken.json] [--fps 60] [--speech-db -40] [--min-sim 0.8] [--device auto]

Without --out it only checks. `--spoken` maps written to spoken Thai, e.g.
{"Bunny Girl": "บันนี่เกิร์ล"}; integers and ๆ are expanded automatically.
Exit code 1 when any cue or gap needs a look: read the report before importing. `heard` is rough
(names and English come out misspelt), so it is evidence for a re-listen, not replacement text.
A one-syllable error can still pass --min-sim; read the whole text/heard list once.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from pathlib import Path

import numpy as np

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.caption_lint import parse_srt  # noqa: E402

MODEL = "airesearch/wav2vec2-large-xlsr-53-th"
FRAME = 0.02            # CTC frame, seconds
LEAD, HOLD, SNAP = 0.04, 0.22, 0.15
GAP_JOIN, MAX_SECONDS, MIN_SECONDS = 0.45, 1.5, 0.27
GAP_FRAMES = 2
MIN_SCORE = 0.35        # below this the aligned time is weak
MIN_HEARD = 3           # characters decoded between cues before it counts as missing speech
SKIP_PENALTY = 1.0      # nats per frame for speech that no cue covers
BLOCK_SECONDS, MARGIN = 60.0, 3.0
NUMBER = re.compile(r"\d[\d,]*")
LATIN = re.compile(r"[A-Za-z]+")


def newmm(text):
    from pythainlp.tokenize import word_tokenize
    return word_tokenize(text, engine="newmm", keep_whitespace=False)


def number_to_thai(text):
    from pythainlp.util import num_to_thaiword
    return num_to_thaiword(int(text.replace(",", "")))


def to_spoken(text, mapping=None, tokenize=newmm, number=number_to_thai):
    """Written cue -> spoken Thai: mapping first (longest key first), then integers, then ๆ."""
    for key in sorted(mapping or {}, key=len, reverse=True):
        text = text.replace(key, mapping[key])
    text = NUMBER.sub(lambda m: number(m.group()), text)
    while "ๆ" in text:
        head, tail = text.split("ๆ", 1)
        words = tokenize(head.strip()) if head.strip() else []
        text = head.rstrip() + (words[-1] if words else "") + tail
    return text


def viterbi(logp, cue_labels, blank, skip_penalty=SKIP_PENALTY):
    """Align all cues in order. Returns [(first_frame, end_frame, score) or None] per cue.

    Between cues a "gap" state accepts silence or, at `skip_penalty` per frame, any speech.
    Score is the mean probability of the cue's characters on their aligned frames (0..1).
    """
    labels, owner = [-1], [-1]                       # -1 = gap state
    for ci, labs in enumerate(cue_labels):
        for k, lab in enumerate(labs):
            if k:
                labels.append(blank)
                owner.append(-2)                     # blank inside a cue
            labels.append(lab)
            owner.append(ci)
        if labs:
            labels.append(-1)
            owner.append(-1)
    labels, owner = np.array(labels), np.array(owner)
    frames, states = len(logp), len(labels)
    if states == 1:
        return [None] * len(cue_labels)
    is_char = owner >= 0
    if frames < is_char.sum():
        return [None] * len(cue_labels)
    gap = np.maximum(logp[:, blank], logp.max(axis=1) - skip_penalty)
    can_skip = np.zeros(states, dtype=bool)          # jump over one blank/gap between unlike chars
    can_skip[2:] = is_char[2:] & is_char[:-2] & (labels[2:] != labels[:-2])
    prev = np.full(states, -np.inf)
    emit = np.where(labels < 0, gap[0], logp[0, labels])
    prev[:2] = emit[:2]
    back = np.zeros((frames, states), dtype=np.int8)
    cols = np.arange(states)
    for t in range(1, frames):
        one = np.r_[-np.inf, prev[:-1]]
        two = np.r_[-np.inf, -np.inf, prev[:-2]]
        two[~can_skip] = -np.inf
        options = np.stack([prev, one, two])
        back[t] = options.argmax(axis=0)
        prev = options[back[t], cols] + np.where(labels < 0, gap[t], logp[t, labels])
    state = states - 1 if prev[-1] >= prev[-2] else states - 2
    if not np.isfinite(prev[state]):
        return [None] * len(cue_labels)
    path = np.empty(frames, dtype=np.int32)
    for t in range(frames - 1, -1, -1):
        path[t] = state
        state -= int(back[t, state])
    out = []
    for ci, labs in enumerate(cue_labels):
        if not labs:
            out.append(None)
            continue
        probs = [float(np.exp(logp[path == s, labels[s]]).mean()) for s in np.flatnonzero(owner == ci)]
        hit = np.flatnonzero(owner[path] == ci)
        out.append((int(hit[0]), int(hit[-1]) + 1, float(np.mean(probs))))
    return out


def blocks(cues, max_seconds=BLOCK_SECONDS):
    """Split cue indices into runs of at most `max_seconds`, cutting at the widest pause."""
    out, start = [], 0
    while start < len(cues):
        end = start + 1
        while end < len(cues) and cues[end][1] - cues[start][0] <= max_seconds:
            end += 1
        if end < len(cues) and end - start > 2:
            half = start + (end - start) // 2
            end = max(range(half + 1, end + 1), key=lambda i: cues[i][0] - cues[i - 1][1])
        out.append(range(start, end))
        start = end
    return out


def speech_runs(db, threshold, join=0.08, minimum=0.05):
    """[(start_s, end_s)] where the 10 ms level stays above `threshold` dBFS."""
    runs = []
    for i in np.flatnonzero(np.asarray(db) > threshold):
        s = i * 0.01
        if runs and s - runs[-1][1] <= join + 1e-9:
            runs[-1][1] = s + 0.01
        else:
            runs.append([s, s + 0.01])
    return [(round(a, 2), round(b, 2)) for a, b in runs if b - a >= minimum - 1e-9]


def retime(cues, aligned, runs, fps, total, min_score=MIN_SCORE):
    """Return (rows, flags): rows are [start_frame, end_frame, text] in cue order."""
    onsets = np.array([a for a, _ in runs]) if runs else np.empty(0)
    flags = [[] for _ in cues]
    starts, ends = [], []
    for i, ((old_s, old_e, _), hit) in enumerate(zip(cues, aligned)):
        if hit is None:
            flags[i].append("not_aligned")
            starts.append(old_s)
            ends.append(old_e)
            continue
        s, e, score = hit
        if score < min_score:
            flags[i].append("timing_weak")
        near = onsets[(onsets >= s - SNAP) & (onsets <= s + 0.05)]
        starts.append(float(near[-1]) if len(near) else max(0.0, s - LEAD))
        ends.append(e)
    limit = int(round(total * fps))
    begin = [min(int(round(s * fps)), limit - 1) for s in starts]
    for i in range(1, len(begin)):
        if begin[i] <= begin[i - 1]:
            begin[i] = begin[i - 1] + 1
            flags[i].append("order_conflict")
    rows = []
    for i, s in enumerate(begin):
        nxt = begin[i + 1] if i + 1 < len(begin) else None
        e = int(round((ends[i] + HOLD) * fps))
        if nxt is not None and nxt / fps - ends[i] < GAP_JOIN:
            e = nxt - GAP_FRAMES
        e = min(max(e, s + int(round(MIN_SECONDS * fps))), s + int(MAX_SECONDS * fps), limit)
        if nxt is not None:
            e = max(min(e, nxt - GAP_FRAMES), s + 1)
        if (e - s) / fps < MIN_SECONDS - 1e-6:
            flags[i].append("too_short")
        rows.append([s, e, cues[i][2]])
    return rows, flags


def uncovered(runs, spans, minimum=0.3):
    """Speech intervals of at least `minimum` seconds that no (start, end) span covers."""
    out = []
    for a, b in runs:
        pos = a
        for s, e in sorted(spans):
            if e <= pos or s >= b:
                continue
            if s - pos >= minimum:
                out.append((round(pos, 2), round(s, 2)))
            pos = max(pos, e)
        if b - pos >= minimum:
            out.append((round(pos, 2), round(b, 2)))
    return out


def timecode(frame, fps):
    ms = int(round(frame * 1000.0 / fps))
    return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)


def rms_db(audio):
    n = len(audio) // 160
    return 20 * np.log10(np.sqrt((audio[:n * 160].reshape(n, 160) ** 2).mean(axis=1)) + 1e-9)


def emissions(audio, device):
    """(log-probabilities at 20 ms frames, vocabulary, blank id, device used)."""
    import torch
    from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
    if device == "auto":
        free = torch.cuda.mem_get_info()[0] if torch.cuda.is_available() else 0
        device = "cuda" if free > 1.8e9 else "cpu"   # fp16 weights ~0.7 GB + activations
    dtype = torch.float16 if device == "cuda" else torch.float32
    proc = Wav2Vec2Processor.from_pretrained(MODEL)
    model = Wav2Vec2ForCTC.from_pretrained(MODEL, dtype=dtype).eval().to(device)
    step, pad, pieces = 160000, 16000, []
    for cs in range(0, len(audio), step):
        st = max(0, cs - pad)
        chunk = audio[st:cs + step + pad]
        if len(chunk) < 400:
            break
        x = proc(chunk, sampling_rate=16000, return_tensors="pt").input_values.to(device, dtype)
        with torch.inference_mode():
            lp = model(x).logits[0].float().log_softmax(-1).cpu().numpy()
        off = (cs - st) // 320
        pieces.append(lp[off:off + step // 320])
    return np.concatenate(pieces), proc.tokenizer.get_vocab(), proc.tokenizer.pad_token_id, device


def similarity(spoken, heard):
    a, b = spoken.replace(" ", ""), heard.replace(" ", "")
    return difflib.SequenceMatcher(None, a, b, False).ratio()


def gaps_between(aligned, frames):
    """[(first_frame, end_frame)] before, between and after the aligned (frame) spans."""
    out, pos = [], 0
    for hit in aligned:
        if hit:
            out.append((pos, hit[0]))
            pos = max(pos, hit[1])
    out.append((pos, frames))
    return [(a, b) for a, b in out if b > a]


def greedy(logp, chars, blank):
    ids = logp.argmax(axis=1)
    keep = [i for k, i in enumerate(ids) if i != blank and (k == 0 or i != ids[k - 1])]
    return "".join(chars.get(int(i), "") for i in keep).replace("|", " ").strip()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("wav", type=Path)
    ap.add_argument("srt", type=Path)
    ap.add_argument("--out", type=Path, help="write the retimed SRT here (must not be the input)")
    ap.add_argument("--report", type=Path)
    ap.add_argument("--spoken", type=Path, help="JSON object: written text -> spoken Thai")
    ap.add_argument("--fps", type=float, default=60.0)
    ap.add_argument("--speech-db", type=float, default=-40.0)
    ap.add_argument("--min-sim", type=float, default=0.8, help="flag text less similar to what was heard")
    ap.add_argument("--device", choices=("auto", "cuda", "cpu"), default="auto")
    a = ap.parse_args(argv)
    if a.out and a.out.resolve() == a.srt.resolve():
        ap.error("--out must not overwrite the input SRT")
    from scripts.asr_words_th import load_audio
    audio = load_audio(a.wav)
    if isinstance(audio, (str, Path)):
        ap.error("input must be a 16 kHz mono 16-bit WAV (ffmpeg -ac 1 -ar 16000)")
    cues = [(s, e, t) for _, s, e, t in parse_srt(a.srt.read_text(encoding="utf-8-sig"))]
    if not cues:
        ap.error("no cues in %s" % a.srt)
    mapping = json.loads(a.spoken.read_text(encoding="utf-8")) if a.spoken else {}
    logp, vocab, blank, device = emissions(audio, a.device)
    chars = {i: c for c, i in vocab.items() if len(c) == 1}
    spoken = [to_spoken(t, mapping) for _, _, t in cues]
    labels = [[vocab[c] for c in s if c in vocab and c not in "| "] for s in spoken]

    aligned = [None] * len(cues)
    for block in blocks(cues):
        lo = max(0, int((cues[block[0]][0] - MARGIN) / FRAME))
        hi = min(len(logp), int((cues[block[-1]][1] + MARGIN) / FRAME))
        for i, hit in zip(block, viterbi(logp[lo:hi], [labels[i] for i in block], blank)):
            if hit:
                aligned[i] = (lo + hit[0], lo + hit[1], hit[2])
    missing = []
    for f0, f1 in gaps_between(aligned, len(logp)):
        heard = greedy(logp[f0:f1], chars, blank)
        if len(heard.replace(" ", "")) >= MIN_HEARD:
            missing.append({"start": round(f0 * FRAME, 2), "end": round(f1 * FRAME, 2), "heard": heard})
    aligned = [h and (h[0] * FRAME, h[1] * FRAME, h[2]) for h in aligned]

    total = len(audio) / 16000
    db = rms_db(audio)
    runs = speech_runs(db, a.speech_db)
    rows, flags = retime(cues, aligned, runs, a.fps, total)
    details = []
    for i, (cue, hit, row) in enumerate(zip(cues, aligned, rows)):
        if LATIN.search(spoken[i]):
            flags[i].append("latin_without_spoken_form")
        d = {"cue": i + 1, "text": cue[2], "old_start": round(cue[0], 3),
             "new_start": round(row[0] / a.fps, 3), "new_end": round(row[1] / a.fps, 3),
             "shift": round(row[0] / a.fps - cue[0], 3), "score": round(hit[2], 3) if hit else None,
             "flags": flags[i]}
        if hit:
            d["heard"] = greedy(logp[int(round(hit[0] / FRAME)):int(round(hit[1] / FRAME)) + 1], chars, blank)
            d["sim"] = round(similarity(spoken[i], d["heard"]), 2)
            if d["sim"] < a.min_sim:
                flags[i].append("text_suspect")
        details.append(d)
    sounds = uncovered(runs, [(r[0] / a.fps, r[1] / a.fps) for r in rows])
    shifts = np.abs([d["shift"] for d in details])
    result = {"cues": len(cues), "flagged": sum(bool(f) for f in flags), "missing_text": missing,
              "uncaptioned_sound": sounds,
              "median_abs_shift": round(float(np.median(shifts)), 3), "max_abs_shift": round(float(shifts.max()), 3),
              "over_0.2s": int((shifts > 0.2).sum()), "device": device,
              "level_db": {"p10": round(float(np.percentile(db, 10)), 1), "p90": round(float(np.percentile(db, 90)), 1)},
              "details": details}
    if a.out:
        text = "\n".join("%d\n%s --> %s\n%s\n" % (n, timecode(s, a.fps), timecode(e, a.fps), t)
                         for n, (s, e, t) in enumerate(rows, 1))
        a.out.write_text(text, encoding="utf-8")
    if a.report:
        a.report.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    for d in details:
        if d["flags"]:
            print("cue %d @%.2fs %s: %s | heard: %s"
                  % (d["cue"], d["new_start"], ",".join(d["flags"]), d["text"], d.get("heard", "-")))
    for m in missing:
        print("missing text %.2f-%.2fs | heard: %s" % (m["start"], m["end"], m["heard"]))
    for s, e in sounds:
        print("note: sound without caption %.2f-%.2fs (breath, laugh, game audio or a dropped word)" % (s, e))
    print("%d cues on %s: start shift median %.3fs, max %.3fs, %d over 0.2s; %d flagged, %d missing-text gaps"
          % (len(cues), device, result["median_abs_shift"], result["max_abs_shift"], result["over_0.2s"],
             result["flagged"], len(missing)))
    return 1 if result["flagged"] or missing else 0


if __name__ == "__main__":
    sys.exit(main())
