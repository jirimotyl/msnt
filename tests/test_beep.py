import numpy as np

from msnt import analysis, config
from msnt.beep import make_beep

SR = 48000


def test_make_beep():
    beep = make_beep(SR)
    assert len(beep) == int(SR * config.BEEP_DURATION_S)
    assert beep.dtype == np.int16
    assert np.max(np.abs(beep.astype(np.int32))) > 9000


def test_detect_tone_onset():
    rng = np.random.default_rng(3)
    audio = rng.normal(0, 0.001, SR * 2).astype(np.float32)
    beep = make_beep(SR).astype(np.float32) / 32767
    start = int(0.5 * SR)
    audio[start : start + len(beep)] += beep
    onset = analysis.detect_tone_onset(audio, SR, config.BEEP_FREQUENCY)
    assert onset is not None
    assert abs(onset - 0.5) < 0.05


def test_detect_tone_onset_no_tone():
    rng = np.random.default_rng(4)
    audio = rng.normal(0, 0.001, SR).astype(np.float32)
    assert analysis.detect_tone_onset(audio, SR, config.BEEP_FREQUENCY) is None


def test_analyze_session_with_beep():
    rng = np.random.default_rng(5)
    recording_start = 1000.0
    audio = rng.normal(0, 0.001, int(SR * 3.0)).astype(np.float32)

    beep = make_beep(SR).astype(np.float32) / 32767
    bstart = int(0.6 * SR)
    audio[bstart : bstart + len(beep)] += beep

    t = np.arange(int(0.4 * SR)) / SR
    envelope = np.minimum(t / 0.02, 1.0) * np.minimum((0.4 - t) / 0.05, 1.0)
    speech = (
        0.2 * envelope * (np.sin(2 * np.pi * 220 * t) + 0.5 * np.sin(2 * np.pi * 440 * t))
    ).astype(np.float32)
    sstart = int(1.1 * SR)
    audio[sstart : sstart + len(speech)] += speech

    trials = [
        {"trial": 1, "image": "a.png", "correct_answer": "pes",
         "image_onset": recording_start + 0.1, "rt_s": 0.6, "timed_out": False},
    ]
    rows = analysis.analyze_session(audio, SR, recording_start, trials, beep=True)
    row = rows[0]
    assert row["beep_onset_s"] != ""
    assert abs(float(row["beep_onset_s"]) - 0.5) < 0.05
    assert abs(float(row["speech_onset_s"]) - 1.0) < 0.08
    assert abs(float(row["naming_latency_s"]) - 0.5) < 0.1
