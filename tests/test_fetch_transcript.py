"""The helper must get a Thai-only video's transcript when no --language is given."""
import importlib.util
import sys
import types
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'skills/youtube-content/scripts/fetch_transcript.py'


def test_no_language_takes_any_available_transcript(monkeypatch):
    spec = importlib.util.spec_from_file_location('fetch_transcript', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    thai = types.SimpleNamespace(fetch=lambda: [types.SimpleNamespace(text='สวัสดี', start=0.0, duration=1.0)])

    class Api:
        def fetch(self, video_id, languages=('en',)):
            raise AssertionError('library default asks for English only')

        def list(self, video_id):
            return [thai]

    monkeypatch.setitem(sys.modules, 'youtube_transcript_api',
                        types.SimpleNamespace(YouTubeTranscriptApi=Api))
    assert module.fetch_transcript('abcdefghijk')[0]['text'] == 'สวัสดี'
