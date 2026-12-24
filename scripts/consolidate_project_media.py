"""Copy every file the current project uses into one folder and relink it there.

Originals are never moved or deleted (GIF/SFX/BGM libraries are shared with
other projects). Files are grouped by kind into subfolders of --dest; a file
already under --dest is left where it is. Dry-run by default; --apply exports a
verified .drp first, copies, relinks per subfolder with MediaPool.RelinkClips
and reads back every clip's File Path.

    python scripts/consolidate_project_media.py --dest "Z:\\armigon\\Why Vtuber"
    python scripts/consolidate_project_media.py --dest "Z:\\armigon\\Why Vtuber" --apply
"""
from __future__ import annotations

import argparse
import datetime as dt
import filecmp
import ntpath
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts.backup_drp import export_verified  # noqa: E402
from scripts.resolve_common import preserved_state, require_resolve  # noqa: E402

GROUPS = (
    ("subtitles", {".srt", ".vtt", ".ass"}),
    ("gif", {".gif"}),
    ("illustrations", {".png", ".jpg", ".jpeg", ".webp", ".mov", ".psd"}),
    ("footage", {".mp4", ".mkv", ".m4v", ".avi"}),
)


def norm(path: str) -> str:
    return ntpath.normcase(ntpath.normpath(path.replace("/", "\\")))


def subfolder_for(path: str, bin_path: str = "") -> str:
    """Pick the destination subfolder from the extension (and bin for audio)."""
    ext = ntpath.splitext(path)[1].lower()
    for name, exts in GROUPS:
        if ext in exts:
            return name
    if ext in {".wav", ".mp3", ".aif", ".aiff", ".flac", ".m4a"}:
        lowered = (path + " " + bin_path).lower()
        return "bgm" if "bgm" in lowered or "music" in lowered else "sfx"
    return "other"


def backup_dir_for(dest: str, override: Path | None) -> Path:
    """The verified .drp is a job file: it sits beside the footage unless told otherwise."""
    return override or Path(dest) / "_work" / "backups"


def plan(clips, dest: str):
    """Return (moves, skipped). clips: dicts with name/id/file/bin."""
    dest_n = norm(dest)
    moves, skipped, taken = [], [], {}
    for clip in clips:
        src = clip["file"]
        if not src:
            continue
        if norm(src).startswith(dest_n + "\\"):
            skipped.append((clip, "already under dest"))
            continue
        sub = subfolder_for(src, clip.get("bin", ""))
        target = ntpath.join(dest, sub, ntpath.basename(src))
        key = norm(target)
        if key in taken and taken[key] != norm(src):
            skipped.append((clip, "name clash with " + taken[key]))
            continue
        taken[key] = norm(src)
        moves.append(dict(clip, sub=sub, target=target))
    return moves, skipped


def conflicts(moves):
    """Targets that already exist with other content: copying would destroy a user's file, reusing it would relink wrongly."""
    return [m for m in moves if Path(m["target"]).exists()
            and not filecmp.cmp(m["file"], m["target"], shallow=False)]


def copy_missing(moves):
    """Copy through a .partial name, so an interrupted run never leaves a half file under the real name."""
    for m in moves:
        target = Path(m["target"])
        if target.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_name(target.name + ".partial")
        shutil.copy2(m["file"], partial)
        partial.replace(target)


def walk(folder, path="Master"):
    for c in folder.GetClipList() or []:
        yield c, path
    for s in folder.GetSubFolderList() or []:
        yield from walk(s, path + "/" + s.GetName())


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dest", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--backup-dir", type=Path, help="default: <dest>/_work/backups")
    a = ap.parse_args()

    resolve = require_resolve()
    pm = resolve.GetProjectManager()
    project = pm.GetCurrentProject()
    mp = project.GetMediaPool()
    items = {c.GetUniqueId(): (c, b) for c, b in walk(mp.GetRootFolder())}
    clips = [dict(id=i, name=c.GetName(), bin=b, file=c.GetClipProperty("File Path") or "")
             for i, (c, b) in items.items()]
    moves, skipped = plan(clips, a.dest)
    print("project:", project.GetName())
    for m in moves:
        print("COPY  %-13s %s" % (m["sub"], m["file"]))
    for clip, why in skipped:
        print("SKIP  %s (%s)" % (clip["file"], why))
    missing = [m for m in moves if not Path(m["file"]).is_file()]
    for m in missing:
        print("MISSING SOURCE", m["file"])
    clashes = conflicts([m for m in moves if m not in missing])
    for m in clashes:
        print("TARGET EXISTS WITH OTHER CONTENT", m["target"])
    if not a.apply:
        print("dry-run: %d to copy, %d skipped, %d missing" % (len(moves), len(skipped), len(missing)))
        return 0
    if missing:
        raise SystemExit("refusing to apply: missing sources")
    if clashes:
        raise SystemExit("refusing to apply: rename or move the files listed above first")

    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    print("drp bytes", export_verified(pm, project, backup_dir_for(a.dest, a.backup_dir) / f"{project.GetName()}-before-consolidate-{stamp}.drp"))
    copy_missing(moves)

    failed = []
    with preserved_state(resolve):
        for sub in sorted({m["sub"] for m in moves}):
            group = [m for m in moves if m["sub"] == sub]
            ok = mp.RelinkClips([items[m["id"]][0] for m in group], ntpath.join(a.dest, sub))
            print("relink %-13s %d clips -> %s" % (sub, len(group), ok))
        for m in moves:
            now = items[m["id"]][0].GetClipProperty("File Path") or ""
            if norm(now) != norm(m["target"]):
                failed.append((m, now))
        saved = pm.SaveProject()
    for m, now in failed:
        print("NOT RELINKED", m["name"], "->", now)
    print("relinked %d/%d" % (len(moves) - len(failed), len(moves)))
    if not saved:
        print("SaveProject failed: the relink is not saved yet")
    return 1 if failed or not saved else 0


if __name__ == "__main__":
    raise SystemExit(main())
