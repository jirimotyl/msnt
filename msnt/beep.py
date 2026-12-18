import numpy as np
import pygame

from . import config


def make_beep(sample_rate=48000, frequency=config.BEEP_FREQUENCY, duration=config.BEEP_DURATION_S):
    n = int(sample_rate * duration)
    t = np.arange(n) / sample_rate
    tone = 0.3 * np.sin(2 * np.pi * frequency * t)
    fade = max(1, int(0.005 * sample_rate))
    envelope = np.ones(n)
    envelope[:fade] = np.linspace(0.0, 1.0, fade)
    envelope[-fade:] = np.linspace(1.0, 0.0, fade)
    return (tone * envelope * 32767).astype(np.int16)


class BeepPlayer:
    def __init__(self, sample_rate=48000):
        pygame.mixer.init(frequency=sample_rate, size=-16, channels=1)
        self._sound = pygame.mixer.Sound(buffer=make_beep(sample_rate).tobytes())

    def play(self):
        self._sound.play()
