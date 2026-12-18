import sys
import threading

import numpy as np


class MicrophoneRecorder:
    def __init__(self, sample_rate=48000, channels=1, device=None):
        self.sample_rate = sample_rate
        self.channels = channels
        self.device = device
        self._blocks = []
        self._lock = threading.Lock()
        self._stream = None

    def _callback(self, indata, frames, time_info, status):
        if status:
            print(f"Varování nahrávání: {status}", file=sys.stderr)
        with self._lock:
            self._blocks.append(indata[:, 0].copy())

    def start(self):
        import sounddevice as sd

        self._blocks = []
        self._stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=self.channels,
            dtype="float32",
            device=self.device,
            callback=self._callback,
        )
        self._stream.start()

    def stop(self):
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        with self._lock:
            if self._blocks:
                audio = np.concatenate(self._blocks)
            else:
                audio = np.zeros(0, dtype=np.float32)
        return audio
