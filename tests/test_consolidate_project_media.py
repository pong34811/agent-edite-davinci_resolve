import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import consolidate_project_media as cpm  # noqa: E402

DEST = "Z:\\armigon\\Why Vtuber"


class SubfolderTests(unittest.TestCase):
    def test_kinds(self):
        self.assertEqual(cpm.subfolder_for("G:\\x\\3.gif\\a.gif"), "gif")
        self.assertEqual(cpm.subfolder_for("C:/d/sub.srt"), "subtitles")
        self.assertEqual(cpm.subfolder_for("D:\\p\\v1.mov"), "illustrations")
        self.assertEqual(cpm.subfolder_for("G:\\Projects\\1.1 bgm\\song.wav"), "bgm")
        self.assertEqual(cpm.subfolder_for("Z:\\SFX\\pop.wav"), "sfx")
        self.assertEqual(cpm.subfolder_for("Z:\\x\\clip.mp4"), "footage")


class PlanTests(unittest.TestCase):
    def test_skips_dest_timelines_and_clashes(self):
        clips = [
            dict(id="1", name="a", file=DEST + "\\a.mp4"),
            dict(id="2", name="tl", file=""),
            dict(id="3", name="p", file="Z:\\SFX\\pop.wav"),
            dict(id="4", name="p2", file="Z:\\SFX_processed\\pop.wav"),
            dict(id="5", name="p", file="z:/sfx/POP.wav"),
        ]
        moves, skipped = cpm.plan(clips, DEST)
        self.assertEqual([m["id"] for m in moves], ["3", "5"])
        self.assertEqual(moves[0]["target"], DEST + "\\sfx\\pop.wav")
        self.assertEqual(sorted(c["id"] for c, _ in skipped), ["1", "4"])


def _move(tmp_path, source_bytes, target_bytes=None):
    src, target = tmp_path / "lib" / "pop.wav", tmp_path / "job" / "sfx" / "pop.wav"
    src.parent.mkdir(parents=True)
    src.write_bytes(source_bytes)
    if target_bytes is not None:
        target.parent.mkdir(parents=True)
        target.write_bytes(target_bytes)
    return {"file": str(src), "target": str(target)}, target


def test_existing_target_with_other_content_is_a_conflict_even_at_the_same_size(tmp_path):
    move, target = _move(tmp_path, b"AAAA", b"BBBB")
    assert cpm.conflicts([move]) == [move]
    cpm.copy_missing([move])
    assert target.read_bytes() == b"BBBB"  # the user's file is never overwritten


def test_missing_target_is_copied_and_identical_target_is_reused(tmp_path):
    move, target = _move(tmp_path, b"AAAA")
    assert cpm.conflicts([move]) == []
    cpm.copy_missing([move, move])  # two clips may share one source
    assert target.read_bytes() == b"AAAA" and cpm.conflicts([move]) == []
    assert [p.name for p in target.parent.iterdir()] == ["pop.wav"]  # no .partial left
