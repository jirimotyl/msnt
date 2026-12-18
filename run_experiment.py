#!/usr/bin/env python3
"""Spouštěč experimentu MS Naming Task (CZ)."""

import argparse
import random
import sys

from msnt import config
from msnt.experiment import run_experiment


def ask_participant_info(language="cs"):
    cancel_text = config.get_texts(language)["cancel"]
    try:
        import tkinter as tk
    except ImportError:
        print("Tkinter není dostupný, používám výchozí ID.")
        return {"id": f"{random.randint(0, 999999):06d}", "session": "001"}

    fields = [
        ("id", f"{random.randint(0, 999999):06d}"),
        ("session", "001"),
        ("surname", ""),
        ("first_name", ""),
        ("age", ""),
        ("edu_years", ""),
    ]
    root = tk.Tk()
    root.withdraw()
    dialog = tk.Toplevel(root)
    dialog.title("MS Naming Task (CZ)")
    dialog.transient(root)
    result = {}

    entries = {}
    for row, (name, default) in enumerate(fields):
        tk.Label(dialog, text=name).grid(row=row, column=0, padx=8, pady=4, sticky="e")
        entry = tk.Entry(dialog)
        entry.insert(0, default)
        entry.grid(row=row, column=1, padx=8, pady=4)
        entries[name] = entry

    def on_ok():
        result.update({name: entry.get() for name, entry in entries.items()})
        dialog.destroy()

    def on_cancel():
        dialog.destroy()

    tk.Button(dialog, text="OK", command=on_ok, width=12).grid(
        row=len(fields), column=0, padx=8, pady=10
    )
    tk.Button(dialog, text=cancel_text, command=on_cancel, width=12).grid(
        row=len(fields), column=1, padx=8, pady=10, sticky="w"
    )
    dialog.protocol("WM_DELETE_WINDOW", on_cancel)
    entries["id"].focus_set()
    root.wait_window(dialog)
    root.destroy()
    if not result:
        sys.exit("Experiment zrušen účastníkem.")
    return result


def main():
    parser = argparse.ArgumentParser(description="MS Naming Task (CZ)")
    parser.add_argument("--stimuli", default=str(config.BASE_DIR / "stimuli.csv"))
    parser.add_argument("--practice", default=str(config.BASE_DIR / "stimuli_practice.csv"))
    parser.add_argument("--data-dir", default=str(config.BASE_DIR / "data"))
    parser.add_argument("--model", default="small", help="Velikost modelu faster-whisper")
    parser.add_argument(
        "--stt",
        choices=["whisper", "voxtral"],
        default="whisper",
        help="Backend přepisu řeči (voxtral vyžaduje MISTRAL_API_KEY a internet)",
    )
    parser.add_argument("--voxtral-model", default="voxtral-mini-latest")
    parser.add_argument("--no-analysis", action="store_true", help="Bez automatické analýzy")
    parser.add_argument("--no-record", action="store_true", help="Bez nahrávání mikrofonu")
    parser.add_argument(
        "--beep",
        action="store_true",
        help="Kalibrační pípnutí na nástup každého obrázku pro přesnou latenci",
    )
    parser.add_argument("--sequential", action="store_true", help="Podněty v pořadí z CSV")
    parser.add_argument("--windowed", action="store_true", help="Okénkový režim místo fullscreenu")
    parser.add_argument("--test-duration", type=float, default=config.TEST_DURATION_S)
    parser.add_argument("--trial-timeout", type=float, default=config.TRIAL_TIMEOUT_S)
    parser.add_argument(
        "--language",
        choices=["cs", "en"],
        default="cs",
        help="Jazyk instrukcí a rozhraní experimentu",
    )
    parser.add_argument(
        "--stt-language",
        default=None,
        help="Jazyk odpovědí pro přepis (výchozí = --language)",
    )
    args = parser.parse_args()

    participant = ask_participant_info(language=args.language)
    session_dir = run_experiment(
        participant,
        stimuli_csv=args.stimuli,
        practice_csv=args.practice,
        data_dir=args.data_dir,
        fullscreen=not args.windowed,
        record=not args.no_record,
        do_analysis=not args.no_analysis,
        model_size=args.model,
        sequential=args.sequential,
        test_duration=args.test_duration,
        trial_timeout=args.trial_timeout,
        stt=args.stt,
        voxtral_model=args.voxtral_model,
        language=args.language,
        stt_language=args.stt_language,
        beep=args.beep,
    )
    print(f"Data uložena do: {session_dir}")


if __name__ == "__main__":
    main()
