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
    blob = zstandard.ZstdCompressor().compress(b"X:/clips/_work/job/used.wav" + b"\x00" * 64).hex()
    with zipfile.ZipFile(tmp_path / "timeline.drt", "w") as archive:
        archive.writestr("SeqContainer/a.xml", f"<FieldsBlob>00000001{blob}</FieldsBlob>")
    result = work_refs.scan(work, [tmp_path / "timeline.drt"])
    assert result["containers"] == {str(tmp_path / "timeline.drt"): ["job/used.wav"]}
    assert result["errors"] == {}
