import wave

import pytest

np = pytest.importorskip("numpy")  # the ASR venv has numpy; the base test env may not

from scripts.asr_words_th import cut_window, join_sara_am, load_audio


def _wav(path, rate=16000, channels=1, samples=(0, 16384, -32768)):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(np.array(samples, dtype=np.int16).tobytes())
    return path


def test_load_audio_decodes_16k_mono_wav(tmp_path):
    out = load_audio(_wav(tmp_path / "a.wav"))
    assert out.dtype == np.float32
    assert out.tolist() == [0.0, 0.5, -1.0]


def test_load_audio_rejects_other_wav_formats(tmp_path):
    with pytest.raises(ValueError):
        load_audio(_wav(tmp_path / "b.wav", rate=48000))


def test_load_audio_passes_non_wav_through():
    assert load_audio("clip.mp4") == "clip.mp4"


def test_cut_window_slices_and_returns_offset():
    audio = np.arange(16000 * 3)
    part, offset = cut_window(audio, (1.0, 2.0))
    assert (len(part), part[0], offset) == (16000, 16000, 1.0)
    whole, offset = cut_window(audio, None)
    assert whole is audio and offset == 0.0


@pytest.mark.parametrize("window", [(2.0, 1.0), (-1.0, 1.0), (5.0, 6.0)])
def test_cut_window_rejects_bad_ranges(window):
    with pytest.raises(ValueError):
        cut_window(np.zeros(16000 * 3), window)


def test_cut_window_needs_decoded_audio():
    with pytest.raises(ValueError):
        cut_window("clip.mp4", (0.0, 1.0))


def test_join_sara_am_merges_pair_and_keeps_time_span():
    chars = [("น", 0.0, 0.1), ("\u0e49", 0.1, 0.2), ("\u0e4d", 0.2, 0.3), ("\u0e32", 0.3, 0.4), ("า", 0.4, 0.5)]
    out = join_sara_am(chars)
    assert "".join(c[0] for c in out) == "น\u0e49\u0e33า"
    assert out[2][1:] == (0.2, 0.4)
