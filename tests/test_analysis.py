import csv
import json
from types import SimpleNamespace

import numpy as np
import pytest

from msnt import analysis
from msnt.data import SessionLogger

SR = 48000


def make_audio(speech_at=0.5, speech_dur=0.4, total=1.5, noise=0.001):
    rng = np.random.default_rng(42)
    audio = rng.normal(0, noise, int(SR * total)).astype(np.float32)
    start = int(speech_at * SR)
    n = int(speech_dur * SR)
    t = np.arange(n) / SR
    envelope = np.minimum(t / 0.02, 1.0) * np.minimum((speech_dur - t) / 0.05, 1.0)
    speech = 0.2 * envelope * (
        np.sin(2 * np.pi * 220 * t) + 0.5 * np.sin(2 * np.pi * 440 * t)
    )
    audio[start : start + n] += speech.astype(np.float32)
    return audio


class FakeModel:
    def transcribe(self, audio_16k, **kwargs):
        assert audio_16k.dtype == np.float32
        segments = [SimpleNamespace(text=" pes ")]
        return iter(segments), None


def test_detect_speech_onset_finds_burst():
    audio = make_audio(speech_at=0.5)
    onset = analysis.detect_speech_onset(audio, SR)
    assert onset is not None
    assert abs(onset - 0.5) < 0.06


def test_detect_speech_onset_silence_returns_none():
    rng = np.random.default_rng(1)
    audio = rng.normal(0, 0.001, SR).astype(np.float32)
    assert analysis.detect_speech_onset(audio, SR) is None


def test_detect_speech_onset_empty():
    assert analysis.detect_speech_onset(np.zeros(0, dtype=np.float32), SR) is None


def test_resample_to_16k():
    audio = make_audio()
    out = analysis.resample_to_16k(audio, SR)
    assert out.dtype == np.float32
    assert abs(len(out) - len(audio) / 3) <= 2


def test_analyze_session_with_fake_model(tmp_path):
    audio = make_audio(speech_at=0.6, total=3.0)
    recording_start = 1000.0
    trials = [
        {"trial": 1, "image": "a.png", "correct_answer": "pes",
         "image_onset": recording_start + 0.1, "rt_s": 0.7, "timed_out": False},
        {"trial": 2, "image": "b.png", "correct_answer": "",
         "image_onset": recording_start + 1.6, "rt_s": None, "timed_out": True},
    ]
    rows = analysis.analyze_session(
        audio, SR, recording_start, trials, model=FakeModel()
    )
    assert len(rows) == 2
    assert rows[0]["transcript"] == "pes"
    assert rows[0]["naming_latency_s"] != ""
    latency = float(rows[0]["naming_latency_s"])
    assert abs(latency - 0.5) < 0.1
    assert rows[1]["timed_out"] is True

    logger = SessionLogger(tmp_path, {"id": "123456"})
    path = logger.save_analysis(rows)
    with open(path, encoding="utf-8") as f:
        stored = list(csv.DictReader(f))
    assert len(stored) == 2
    assert stored[0]["transcript"] == "pes"


def test_transcribe_voxtral_requires_api_key(monkeypatch):
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="MISTRAL_API_KEY"):
        analysis.transcribe_voxtral(np.zeros(SR, dtype=np.float32), SR)


def test_transcribe_voxtral_posts_to_api(monkeypatch):
    monkeypatch.setenv("MISTRAL_API_KEY", "test-key")
    captured = {}

    class FakeResponse:
        def read(self):
            return json.dumps({"text": " pes "}).encode()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def fake_urlopen(request, timeout=None):
        captured["url"] = request.full_url
        captured["auth"] = request.headers.get("Authorization")
        captured["body"] = request.data
        return FakeResponse()

    monkeypatch.setattr(analysis.urllib.request, "urlopen", fake_urlopen)
    text = analysis.transcribe_voxtral(np.zeros(SR, dtype=np.float32), SR, language="cs")
    assert text == "pes"
    assert captured["url"].endswith("/v1/audio/transcriptions")
    assert captured["auth"] == "Bearer test-key"
    assert b"voxtral-mini-latest" in captured["body"]
    assert b"audio/wav" in captured["body"]
    assert b'name="language"' in captured["body"]
    assert b"\r\ncs\r\n" in captured["body"]


def test_analyze_session_voxtral_backend(monkeypatch):
    monkeypatch.setattr(
        analysis, "transcribe_voxtral", lambda audio, sr, **kwargs: "pes"
    )
    audio = make_audio(speech_at=0.6, total=3.0)
    trials = [
        {"trial": 1, "image": "a.png", "correct_answer": "pes",
         "image_onset": 1000.1, "rt_s": 0.7, "timed_out": False},
    ]
    rows = analysis.analyze_session(audio, SR, 1000.0, trials, stt_backend="voxtral")
    assert rows[0]["transcript"] == "pes"
    assert rows[0]["naming_latency_s"] != ""


def test_session_logger_responses(tmp_path):
    logger = SessionLogger(tmp_path, {"id": "abc", "session": "001"})
    logger.log_trial(
        {"trial": 1, "image": "stimuli/a.png", "correct_answer": "pes",
         "image_onset": "1000.100", "response": "space", "rt_s": "0.512",
         "timed_out": False}
    )
    logger.update_session(consent=True, recording=True)
    logger.finish()
    with open(logger.session_dir / "responses.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert rows[0]["rt_s"] == "0.512"
    assert (logger.session_dir / "session.json").exists()
