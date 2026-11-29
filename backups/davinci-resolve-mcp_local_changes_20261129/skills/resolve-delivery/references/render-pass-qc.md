# Render-pass cross-check recipe

Read-only QC of a render pass produced by someone else. ffmpeg/ffprobe on the finished
files only — no Resolve connection, so it is safe to run while another agent holds the
Resolve write turn.

## 1. Re-measure loudness yourself

```
ffmpeg -hide_banner -nostats -i <file> -af ebur128=peak=true -f null -
```

Parse the LAST occurrence in stderr of each line — the meter prints per-frame lines and a
summary at the end; the summary is authoritative:

```
I:         -23.4 LUFS
Peak:       -0.6 dBFS
```

Compare against the producer's measurement JSON, matched by the same index order as the
render list (`NN.mov` -> entry N). Tolerance: **0.2 dB** on integrated LUFS and on true
peak. A wider gap means the file is not the one that was measured (wrong timeline, a
re-render after the measurement, or a measurement taken before an edit). Report it; do not
"fix" the number.

## 2. Duration in frames

```
planned_s  = (end_frame - start_frame) / timeline_fps
measured_s = ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 <file>
ok = abs(measured_s - planned_s) * timeline_fps <= 1.0
```

`end_frame` in the plan is EXCLUSIVE (`start_frame + round(dur * fps)`), so the difference
is the clip length itself — do not add a frame. Exactly 0 frames off is the expected result
for a correct render.

## 3. Verify a .drp backup without importing it

A `.drp` is a zip; read it directly.

- `project.xml` -> `<ProjectName>NAME</ProjectName>`
- `SeqContainer/*.xml` -> one entry per timeline

```python
import zipfile, re
z = zipfile.ZipFile(path)
px = z.read("project.xml").decode("utf-8", "replace")
name = re.findall(r"<ProjectName[^>]*>([^<]+)<", px)
timelines = [n for n in z.namelist() if n.startswith("SeqContainer/")]
```

No Resolve connection and no risk of loading over the live project. Use it before a
destructive batch to prove the backup matches the live project (name + timeline count).

## 4. Waiting on a long pass

Poll for the measurement file with a detached background process (notify on completion) that
then re-measures and writes the report. Holding the turn open with sleeps burns the session
and blocks other work. While another agent holds the Resolve write turn, do not run a second
Resolve script — it queues behind `SaveProject` and races `SetCurrentTimeline`.
