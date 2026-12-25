import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from qc_cut_joins import SR, best_lag, db  # noqa: E402


def test_best_lag_reports_how_late_the_render_is():
    expected = np.random.default_rng(1).standard_normal(SR).astype(np.float32)
    late = np.concatenate([np.zeros(240, np.float32), expected])[:SR]
    lag, corr = best_lag(expected, late, SR // 2)
    assert lag == 240
    assert corr > 0.99


def test_digital_silence_has_no_lag():
    silent = np.zeros(SR, np.float32)
    assert best_lag(silent, silent, SR // 2) == (None, None)
    assert db(silent) == pytest.approx(-180.0)
