import csv
import json
from datetime import datetime
from pathlib import Path

RESPONSE_FIELDS = [
    "trial",
    "image",
    "correct_answer",
    "image_onset",
    "response",
    "rt_s",
    "timed_out",
]

ANALYSIS_FIELDS = [
    "trial",
    "image",
    "correct_answer",
    "rt_s",
    "timed_out",
    "beep_onset_s",
    "speech_onset_s",
    "naming_latency_s",
    "transcript",
]


class SessionLogger:
    def __init__(self, data_dir, participant):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.participant = dict(participant)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        participant_id = str(participant.get("id") or "000000")
        self.session_dir = self.data_dir / f"{participant_id}_{timestamp}"
        self.session_dir.mkdir(parents=True, exist_ok=True)
        self._responses_path = self.session_dir / "responses.csv"
        self._analysis_path = self.session_dir / "analysis.csv"
        self._write_json(
            self.session_dir / "session.json",
            {
                "participant": self.participant,
                "started": datetime.now().isoformat(timespec="seconds"),
                "consent": None,
                "recording": None,
                "finished": None,
            },
        )
        with open(self._responses_path, "w", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, fieldnames=RESPONSE_FIELDS).writeheader()

    @staticmethod
    def _write_json(path, payload):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    def update_session(self, **kwargs):
        path = self.session_dir / "session.json"
        with open(path, encoding="utf-8") as f:
            payload = json.load(f)
        payload.update(kwargs)
        self._write_json(path, payload)

    def log_trial(self, row):
        with open(self._responses_path, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=RESPONSE_FIELDS)
            writer.writerow(row)

    def save_audio(self, audio, sample_rate):
        import soundfile as sf

        path = self.session_dir / "recording.wav"
        sf.write(str(path), audio, sample_rate)
        return path

    def save_analysis(self, rows):
        with open(self._analysis_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=ANALYSIS_FIELDS)
            writer.writeheader()
            for row in rows:
                writer.writerow(row)
        return self._analysis_path

    def finish(self):
        self.update_session(finished=datetime.now().isoformat(timespec="seconds"))
