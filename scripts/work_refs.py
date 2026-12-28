"""List which files of a job's _work folder Resolve still refers to (read-only, nothing is changed).

    python scripts/work_refs.py <_work dir> --scan <project library or folder with .drp/.drt> [...] [--json OUT]

Reads Project.db (sqlite, opened read-only) and .drp/.drt (zip), including the hex and zstd
encoded blobs Resolve keeps media paths in. A file is "referenced" when its name appears next to
its folder name. No match is evidence, not proof: check the live project before deleting media.
Needs: zstandard.
"""
import argparse
import json
import re
import sqlite3
import zipfile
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


def references(container, names, folders):
    """Return (file names, _work sub-folders) that the container mentions."""
    extensions = sorted({Path(n).suffix for n in names if Path(n).suffix}, key=len, reverse=True)
    ext = re.compile("|".join(map(re.escape, extensions)), re.I) if extensions else None
    lengths = sorted({len(n) for n in names})
    hit_names, hit_folders = set(), set()
    for text in texts(container):
        low = text.lower().replace("\\", "/")
        if "_work/" in low:
            hit_folders.update(f for f in folders if f"_work/{f}/" in low or f"_work/{f}\x00" in low)
        if ext:
            for match in ext.finditer(low):
                for length in lengths:
                    candidate = low[max(0, match.end() - length):match.end()]
                    if candidate in names:
                        hit_names.add(candidate)
    return hit_names, hit_folders


def scan(work, roots):
    work = Path(work)
    files = [p for p in work.rglob("*") if p.is_file() and p.name != "desktop.ini"]
    names = {p.name.lower() for p in files}
    folders = {p.parent.relative_to(work).as_posix().lower() for p in files} - {"."}
    containers = []
    for root in map(Path, roots):
        found = [root] if root.is_file() else [p for p in root.rglob("*") if p.suffix.lower() in CONTAINERS]
        containers += [p for p in found if p.name.lower() != "user.db"]
    result = {"containers": {}, "errors": {}}
    for container in containers:
        try:
            hit_names, hit_folders = references(container, names, folders)
        except (sqlite3.Error, zipfile.BadZipFile, OSError) as error:
            result["errors"][str(container)] = str(error)
            continue
        # a bare name like "a.wav" can exist anywhere; count it only when its folder is mentioned too
        paths = [p.relative_to(work).as_posix() for p in files
                 if p.name.lower() in hit_names and p.parent.relative_to(work).as_posix().lower() in hit_folders]
        if paths:
            result["containers"][str(container)] = paths
    result["scanned"] = len(containers)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("work", type=Path)
    parser.add_argument("--scan", nargs="+", required=True, type=Path)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args(argv)
    result = scan(args.work, args.scan)
    if args.json:
        args.json.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"scanned {result['scanned']} containers, {len(result['errors'])} unreadable")
    for container, paths in result["containers"].items():
        print(f"{len(paths):5d} referenced  {container}")
    if result["errors"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
