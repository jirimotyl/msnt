import csv
import os
import time
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np
import pygame
import pytest

from msnt import experiment
from msnt.presentation import Presentation

SR = 48000


@pytest.fixture()
def stimuli_dir(tmp_path):
    stimuli = tmp_path / "stimuli"
    practice = stimuli / "practice"
    practice.mkdir(parents=True)
    pygame.init()
    for i in range(1, 4):
        surface = pygame.Surface((320, 240))
        surface.fill((i * 60, 100, 150))
        pygame.image.save(surface, str(stimuli / f"stimulus{i:02d}.png"))
    surface = pygame.Surface((320, 240))
    surface.fill((200, 100, 50))
    pygame.image.save(surface, str(practice / "stimulus01.png"))
    (tmp_path / "stimuli.csv").write_text(
        "image,correct_answer\n"
        "stimuli/stimulus01.png,pes\n"
        "stimuli/stimulus02.png,strom\n"
        "stimuli/stimulus03.png,\n",
        encoding="utf-8",
    )
    (tmp_path / "stimuli_practice.csv").write_text(
        "image,correct_answer\nstimuli/practice/stimulus01.png,kočka\n",
        encoding="utf-8",
    )
    yield tmp_path
    pygame.quit()


def test_show_text_advances_on_space():
    pres = Presentation(fullscreen=False, size=(800, 600))
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    assert pres.show_text("Testovací text") == "space"
    pres.close()


def test_run_trial_rt_and_timeout():
    pres = Presentation(fullscreen=False, size=(800, 600))
    surface = pygame.Surface((320, 240))
    surface.fill((10, 20, 30))
    pygame.image.save(surface, "/tmp/msnt_test_stimulus.png")

    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    onset, rt, timed_out, status = pres.run_trial("/tmp/msnt_test_stimulus.png", timeout=5.0)
    assert status == "space"
    assert rt is not None and rt >= 0
    assert timed_out is False

    onset, rt, timed_out, status = pres.run_trial("/tmp/msnt_test_stimulus.png", timeout=0.2)
    assert status == "timeout"
    assert timed_out is True
    assert rt is None
    pres.close()


class AutoPresentation:
    def __init__(self, fullscreen=True, size=None):
        pass

    def show_text(self, text, hint=""):
        return "space"

    def countdown(self, start=3):
        return True

    def run_trial(self, image_path, caption=None, timeout=5.0, on_onset=None):
        onset = time.monotonic()
        if on_onset is not None:
            on_onset()
        time.sleep(0.6)
        return onset, 0.5, False, "space"

    def close(self):
        pass


class FakeRecorder:
    def __init__(self, sample_rate=SR):
        self.sample_rate = sample_rate

    def start(self):
        pass

    def stop(self):
        rng = np.random.default_rng(7)
        audio = rng.normal(0, 0.001, SR * 2).astype(np.float32)
        t = np.arange(int(0.3 * SR)) / SR
        burst = 0.2 * np.sin(2 * np.pi * 220 * t)
        audio[SR // 2 : SR // 2 + len(burst)] += burst.astype(np.float32)
        return audio


class FakeModel:
    def transcribe(self, audio_16k, **kwargs):
        return iter([SimpleNamespace(text="pes")]), None


def test_full_experiment_flow(stimuli_dir, tmp_path, monkeypatch):
    monkeypatch.setattr(experiment, "Presentation", AutoPresentation)
    monkeypatch.setattr(experiment, "MicrophoneRecorder", FakeRecorder)
    monkeypatch.setattr(experiment.analysis, "load_model", lambda size: FakeModel())

    session_dir = experiment.run_experiment(
        {"id": "smith", "session": "001"},
        stimuli_csv=stimuli_dir / "stimuli.csv",
        practice_csv=stimuli_dir / "stimuli_practice.csv",
        data_dir=tmp_path / "data",
        fullscreen=False,
        sequential=True,
        test_duration=60,
    )

    with open(session_dir / "responses.csv", encoding="utf-8") as f:
        responses = list(csv.DictReader(f))
    assert len(responses) == 3
    assert responses[0]["image"] == "stimuli/stimulus01.png"
    assert responses[0]["rt_s"] == "0.500"

    assert (session_dir / "recording.wav").exists()
    with open(session_dir / "analysis.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 3
    assert rows[0]["transcript"] == "pes"
    assert rows[0]["naming_latency_s"] != ""
