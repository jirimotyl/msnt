import csv
import random
import time
from pathlib import Path

from . import analysis, config
from .data import SessionLogger
from .presentation import Presentation
from .recorder import MicrophoneRecorder


def load_stimuli(csv_path):
    csv_path = Path(csv_path)
    stimuli = []
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            image = row.get("image", "").strip()
            if not image:
                continue
            stimuli.append(
                {
                    "image": image,
                    "path": csv_path.parent / image,
                    "correct_answer": (row.get("correct_answer") or "").strip(),
                }
            )
    return stimuli


def run_experiment(
    participant,
    stimuli_csv=config.BASE_DIR / "stimuli.csv",
    practice_csv=config.BASE_DIR / "stimuli_practice.csv",
    data_dir=config.BASE_DIR / "data",
    fullscreen=True,
    record=True,
    do_analysis=True,
    model_size="small",
    sequential=False,
    test_duration=config.TEST_DURATION_S,
    trial_timeout=config.TRIAL_TIMEOUT_S,
    stt="whisper",
    voxtral_model="voxtral-mini-latest",
    language="cs",
    stt_language=None,
    beep=False,
):
    texts = config.get_texts(language)
    stt_language = stt_language or language
    stimuli = load_stimuli(stimuli_csv)
    practice = load_stimuli(practice_csv)
    if not stimuli:
        raise RuntimeError(f"Žádné podněty nenalezeny v {stimuli_csv}")
    if not sequential:
        random.shuffle(stimuli)

    logger = SessionLogger(data_dir, participant)
    pres = Presentation(fullscreen=fullscreen)
    trials_log = []
    recording = False
    recorder = None
    audio = None
    recording_start = None
    aborted = False

    try:
        result = pres.show_text(texts["instructions"], hint=texts["hint"])
        if result in ("escape", "quit"):
            aborted = True
        if not aborted:
            result = pres.show_text(
                texts["consent"],
                hint=texts["consent_hint"],
            )
            logger.update_session(consent=result == "space")
            if result != "space":
                aborted = True
        if not aborted and practice:
            if pres.show_text(texts["practice_intro"], hint=texts["hint"]) == "space":
                if pres.show_text(texts["practice_instruction"], hint=texts["hint"]) == "space":
                    for item in practice:
                        onset, rt, timed_out, status = pres.run_trial(
                            item["path"], caption=item["correct_answer"],
                            timeout=config.PRACTICE_TIMEOUT_S,
                        )
                        if status in ("escape", "quit"):
                            aborted = True
                            break
                else:
                    aborted = True
        if not aborted and pres.countdown():
            beep_player = None
            if beep:
                try:
                    from .beep import BeepPlayer

                    beep_player = BeepPlayer(sample_rate=config.SAMPLE_RATE)
                except Exception as exc:
                    print(f"Pípnutí není dostupné ({exc}); pokračuji bez něj.")
            if record:
                try:
                    recorder = MicrophoneRecorder(sample_rate=config.SAMPLE_RATE)
                    recorder.start()
                    recording = True
                    recording_start = time.monotonic()
                except Exception as exc:
                    print(f"Nahrávání není dostupné ({exc}); pokračuji bez nahrávání.")
                    recorder = None
            logger.update_session(recording=recording)
            test_start = time.monotonic()
            for index, item in enumerate(stimuli, start=1):
                if time.monotonic() - test_start >= test_duration:
                    break
                onset, rt, timed_out, status = pres.run_trial(
                    item["path"],
                    timeout=trial_timeout,
                    on_onset=beep_player.play if beep_player else None,
                )
                row = {
                    "trial": index,
                    "image": item["image"],
                    "correct_answer": item["correct_answer"],
                    "image_onset": f"{onset:.3f}",
                    "response": status,
                    "rt_s": f"{rt:.3f}" if rt is not None else "",
                    "timed_out": timed_out,
                }
                logger.log_trial(row)
                trials_log.append(
                    {
                        "trial": index,
                        "image": item["image"],
                        "correct_answer": item["correct_answer"],
                        "image_onset": onset,
                        "rt_s": rt,
                        "timed_out": timed_out,
                    }
                )
                if status in ("escape", "quit"):
                    aborted = True
                    break
        if recording and recorder is not None:
            audio = recorder.stop()
            logger.save_audio(audio, config.SAMPLE_RATE)
    finally:
        pres.close()
        logger.finish()

    if do_analysis and recording and audio is not None and trials_log:
        print("Probíhá automatická analýza nahrávek…")
        try:
            if stt == "voxtral":
                rows = analysis.analyze_session(
                    audio,
                    config.SAMPLE_RATE,
                    recording_start,
                    trials_log,
                    stt_backend="voxtral",
                    voxtral_model=voxtral_model,
                    language=stt_language,
                    beep=beep_player is not None,
                )
            else:
                model = analysis.load_model(model_size)
                rows = analysis.analyze_session(
                    audio,
                    config.SAMPLE_RATE,
                    recording_start,
                    trials_log,
                    model=model,
                    language=stt_language,
                    beep=beep_player is not None,
                )
            path = logger.save_analysis(rows)
            print(f"Analýza uložena: {path}")
        except Exception as exc:
            print(f"Automatická analýza selhala: {exc}")

    return logger.session_dir
