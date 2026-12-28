"""List which files of a job's _work folder Resolve still refers to (read-only, nothing is changed).

    python scripts/work_refs.py <_work dir> --scan <project library or folder with .drp/.drt> [...] [--json OUT]

Reads Project.db (sqlite, opened read-only) and .drp/.drt (zip), including the hex and zstd
encoded blobs Resolve keeps media paths in. "referenced" = the file name and its
"<job>/_work/..." folder both appear. "maybe" = only one of them does; treat it as unsure.
No match is evidence, not proof: check the live project before deleting media.
Needs: zstandard.
"""
import argparse
import json
import re
import sqlite3
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import zstandard

ZSTD = b"\x28\xb5\x2f\xfd"
HEX_RUN = re.compile(rb"(?:[0-9a-fA-F]{2}){24,}")
CONTAINERS = {".db", ".drp", ".drt"}


def unzstd(data):
    start = data.find(ZSTD)
    while start != -1:
        try:
            yield zstandard.ZstdDecompressor().decompressobj().decompress(data[start:])
        except zstandard.ZstdError:
            pass
        start = data.find(ZSTD, start + 4)


def expand(data):
    """The bytes themselves plus everything packed inside them."""
    yield data
    yield from unzstd(data)
    for match in HEX_RUN.finditer(data):
        raw = bytes.fromhex(match.group().decode())
        yield raw
        yield from unzstd(raw)


def raw_chunks(path):
    if path.suffix.lower() == ".db":
        con = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro&immutable=1", uri=True)
        try:
            for (table,) in con.execute("select name from sqlite_master where type='table'").fetchall():
                for row in con.execute(f'select * from "{table}"'):
                    for value in row:
                        if isinstance(value, str) and len(value) > 8:
                            yield value.encode()
                        elif isinstance(value, bytes) and len(value) > 8:
                            yield value
        finally:
            con.close()
    else:
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                yield archive.read(name)


def texts(path):
    for chunk in raw_chunks(path):
        for data in expand(chunk):
            yield data.decode("utf-8", "ignore")
            if b"\x00" in data:  # utf-16 strings inside binary blobs
                for offset in (0, 1):
                    yield data[offset:].decode("utf-16-le", "ignore")
                    yield data[offset:].decode("utf-16-be", "ignore")


SEQUENCE = re.compile(r"\[(\d+)-(\d+)\](\.\w+)")


def references(container, names, folders):
    """Return (file names, folder keys) that the container mentions.

    A folder key is "<job folder>/_work[/sub]", matched anywhere in the text, because Resolve
    often stores a clip's directory and its file name in separate fields.
    """
    extensions = sorted({Path(n).suffix for n in names if Path(n).suffix}, key=len, reverse=True)
    ext = re.compile("|".join(map(re.escape, extensions)), re.I) if extensions else None
    lengths = sorted({len(n) for n in names})
    hit_names, hit_folders, sequences = set(), set(), set()
    for text in texts(container):
        low = text.lower().replace("\\", "/")
        if "_work" in low:
            hit_folders.update(f for f in folders if f in low)
        if ext:
            for match in ext.finditer(low):
                for length in lengths:
                    candidate = low[max(0, match.end() - length):match.end()]
                    if candidate in names:
                        hit_names.add(candidate)
        if "[" in low:  # image sequence: frame[0001-0100].png
            for match in SEQUENCE.finditer(low):
                prefix = low[max(0, match.start() - 120):match.start()].rsplit("/", 1)[-1]
                sequences.add((prefix, int(match[1]), int(match[2]), match[3]))
    for prefix, first, last, suffix in sequences:
        for name in names:
            number = re.search(r"(\d+)" + re.escape(suffix) + "$", name)
            if number and first <= int(number[1]) <= last:
                head = name[:number.start(1)]
                if prefix.endswith(head):
                    hit_names.add(name)
    return hit_names, hit_folders


def inventory(works):
    """(path, lower-case name, job folder key, "_work/sub" key or None at the root) for every file."""
    rows = []
    for work in works:
        for path in work.rglob("*"):
            if not path.is_file() or path.name == "desktop.ini":
                continue
            sub = path.parent.relative_to(work).as_posix()
            tail = work.name + ("" if sub == "." else f"/{sub}")
            key = f"{work.resolve().parent.name}/{tail}".lower()
            rows.append((path, path.name.lower(), key, None if sub == "." else tail.lower()))
    return rows


def classify(rows, hit_names, hit_folders):
    """Split the mentioned files into certain references and maybes."""
    sure, maybe = [], []
    for path, name, folder, tail in rows:
        if name in hit_names and folder in hit_folders:
            sure.append(path)
        # not proof, but not safe to drop: a long name alone, the name under another job's
        # "_work/sub" (the job may have been renamed), or this job's sub-folder alone
        elif (name in hit_names and (len(Path(name).stem) >= 12 or tail in hit_folders)) \
                or (tail and folder in hit_folders):
            maybe.append(path)
    return sure, maybe


def _check(job):
    container, names, folders = job
    try:
        return container, references(container, names, folders), None
    except Exception as error:  # an unreadable container must never look like "no reference"
        return container, None, f"{type(error).__name__}: {error}"


def scan(work, roots, jobs=1):
    """Check one _work folder (relative paths) or a list of them (absolute paths)."""
    single = isinstance(work, (str, Path))
    works = [Path(work)] if single else [Path(w) for w in work]
    rows = inventory(works)
    names = {r[1] for r in rows}
    folders = {key for r in rows for key in r[2:] if key}
    containers = []
    for root in map(Path, roots):
        found = [root] if root.is_file() else [p for p in root.rglob("*") if p.suffix.lower() in CONTAINERS]
        # only Project.db: Thumbs.db and friends are not Resolve projects
        containers += [p for p in found if p.suffix.lower() != ".db" or p.name.lower() == "project.db"]
    result = {"containers": {}, "possible": {}, "errors": {}}
    queue = [(c, names, folders) for c in containers]
    pool = ProcessPoolExecutor(jobs) if jobs > 1 else None
    try:
        for container, hits, error in (pool.map(_check, queue) if pool else map(_check, queue)):
            if error:
                result["errors"][str(container)] = error
                continue
            for label, found in zip(("containers", "possible"), classify(rows, *hits)):
                if found:
                    result[label][str(container)] = [
                        p.relative_to(works[0]).as_posix() if single else p.as_posix() for p in found]
    finally:
        if pool:
            pool.shutdown()
    result["scanned"] = len(containers)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("work", type=Path, nargs="+")
    parser.add_argument("--scan", nargs="+", required=True, type=Path)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--jobs", type=int, default=1, help="containers read in parallel")
    args = parser.parse_args(argv)
    result = scan(args.work[0] if len(args.work) == 1 else args.work, args.scan, args.jobs)
    if args.json:
        args.json.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"scanned {result['scanned']} containers, {len(result['errors'])} unreadable")
    for label, title in (("containers", "referenced"), ("possible", "maybe")):
        for container, paths in result[label].items():
            print(f"{len(paths):5d} {title}  {container}")
    if result["errors"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
