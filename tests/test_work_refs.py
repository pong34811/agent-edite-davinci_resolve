import sys
import zipfile
from pathlib import Path

import pytest

zstandard = pytest.importorskip("zstandard")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import work_refs  # noqa: E402


def test_finds_a_reference_packed_in_a_hex_zstd_blob(tmp_path):
    work = tmp_path / "_work"
    (work / "job").mkdir(parents=True)
    (work / "job" / "used.wav").write_bytes(b"a")
    (work / "job" / "junk.wav").write_bytes(b"b")
    blob = zstandard.ZstdCompressor().compress(f"X:/{tmp_path.name}/_work/job/used.wav".encode() + b"\x00" * 64).hex()
    with zipfile.ZipFile(tmp_path / "timeline.drt", "w") as archive:
        archive.writestr("SeqContainer/a.xml", f"<FieldsBlob>00000001{blob}</FieldsBlob>")
    result = work_refs.scan(work, [tmp_path / "timeline.drt"])
    assert result["containers"] == {str(tmp_path / "timeline.drt"): ["job/used.wav"]}
    assert result["errors"] == {}


def container(tmp_path, text):
    path = tmp_path / "timeline.drt"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("a.xml", text)
    return path


def test_split_fields_root_files_and_sequences(tmp_path):
    work = tmp_path / "ep1" / "_work"
    (work / "seq").mkdir(parents=True)
    for name in ("root.wav", "seq/f_0001.png", "seq/f_0002.png", "seq/notes.txt"):
        (work / name).write_bytes(b"a")
    drt = container(tmp_path, "<Dir>X:\\ep1\\_work</Dir><Name>root.wav</Name>"
                              "<Path>X:/ep1/_work/seq/f_[0001-0002].png</Path>")
    result = work_refs.scan(work, [drt])
    assert sorted(result["containers"][str(drt)]) == ["root.wav", "seq/f_0001.png", "seq/f_0002.png"]
    assert result["possible"][str(drt)] == ["seq/notes.txt"]


def test_other_job_folder_is_only_a_maybe_and_bad_container_is_an_error(tmp_path):
    work = tmp_path / "ep1" / "_work"
    (work / "job").mkdir(parents=True)
    (work / "job" / "a.wav").write_bytes(b"a")
    drt = container(tmp_path, "X:/ep2/_work/job/a.wav")
    bad = tmp_path / "Project.db"
    bad.write_bytes(b"not a database" * 100)
    result = work_refs.scan([work], [drt, bad])
    assert result["containers"] == {}
    assert result["possible"] == {str(drt): [(work / "job" / "a.wav").as_posix()]}
    assert list(result["errors"]) == [str(bad)]
