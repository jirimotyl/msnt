import io
import json
import os
import urllib.request

import numpy as np

from . import config

TARGET_SAMPLE_RATE = 16000
VOXTRAL_BASE_URL = "https://api.mistral.ai/v1"


def resample_to_16k(audio, sample_rate):
    audio = np.asarray(audio, dtype=np.float32)
    if sample_rate == TARGET_SAMPLE_RATE or len(audio) == 0:
        return audio
    target_length = int(len(audio) * TARGET_SAMPLE_RATE / sample_rate)
    old_times = np.arange(len(audio)) / sample_rate
    new_times = np.arange(target_length) / TARGET_SAMPLE_RATE
    return np.interp(new_times, old_times, audio).astype(np.float32)


def frame_rms(audio, sample_rate, frame_ms=20):
    frame = max(1, int(sample_rate * frame_ms / 1000))
    count = len(audio) // frame
    if count == 0:
        return np.zeros(0), frame / sample_rate
    frames = audio[: count * frame].reshape(count, frame)
    rms = np.sqrt((frames.astype(np.float64) ** 2).mean(axis=1))
    return rms, frame / sample_rate


def detect_speech_onset(audio, sample_rate, snr_threshold=4.0, skip_s=0.1, min_frames=2):
    if len(audio) == 0:
        return None
    rms, frame_duration = frame_rms(audio, sample_rate)
    if len(rms) == 0:
        return None
    noise_floor = np.percentile(rms, 20)
    threshold = max(noise_floor * snr_threshold, 1e-4)
    above = rms > threshold
    first_frame = int(skip_s / frame_duration)
    for i in range(first_frame, len(above) - min_frames + 1):
        if above[i : i + min_frames].all():
            return i * frame_duration
    return None


def detect_tone_onset(audio, sample_rate, frequency, frame_ms=10, snr_threshold=4.0, min_frames=2):
    if len(audio) == 0:
        return None
    t = np.arange(len(audio)) / sample_rate
    demod = audio * np.exp(-2j * np.pi * frequency * t)
    win = max(1, int(sample_rate * 0.02))
    csum = np.concatenate([[0j], np.cumsum(demod)])
    envelope = np.abs((csum[win:] - csum[:-win]) / win)
    frame = max(1, int(sample_rate * frame_ms / 1000))
    count = len(envelope) // frame
    if count == 0:
        return None
    frames = envelope[: count * frame].reshape(count, frame)
    power = np.sqrt((frames**2).mean(axis=1))
    noise_floor = np.percentile(power, 20)
    threshold = max(noise_floor * snr_threshold, 1e-4)
    above = power > threshold
    for i in range(0, len(above) - min_frames + 1):
        if above[i : i + min_frames].all():
            return (i * frame + win / 2) / sample_rate
    return None


def load_model(model_size="small", device="cpu"):
    from faster_whisper import WhisperModel

    return WhisperModel(model_size, device=device, compute_type="int8")


def transcribe(model, audio, sample_rate, language="cs"):
    audio_16k = resample_to_16k(audio, sample_rate)
    if len(audio_16k) < TARGET_SAMPLE_RATE // 4:
        return ""
    segments, _ = model.transcribe(
        audio_16k,
        language=language,
        beam_size=1,
        condition_on_previous_text=False,
        vad_filter=False,
    )
    return " ".join(segment.text.strip() for segment in segments).strip()


def _wav_bytes(audio, sample_rate):
    import soundfile as sf

    buffer = io.BytesIO()
    sf.write(buffer, audio, sample_rate, format="WAV")
    return buffer.getvalue()


def transcribe_voxtral(
    audio,
    sample_rate,
    api_key=None,
    model="voxtral-mini-latest",
    language=None,
    base_url=VOXTRAL_BASE_URL,
    timeout=120,
):
    api_key = api_key or os.environ.get("MISTRAL_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Pro přepis přes Voxtral nastavte proměnnou prostředí MISTRAL_API_KEY."
        )
    if len(audio) < sample_rate // 4:
        return ""
    boundary = "msnt-voxtral-boundary"
    parts = [
        (
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"model\"\r\n\r\n"
            f"{model}\r\n"
        ).encode(),
    ]
    if language:
        parts.append(
            (
                f"--{boundary}\r\nContent-Disposition: form-data; name=\"language\"\r\n\r\n"
                f"{language}\r\n"
            ).encode()
        )
    parts += [
        (
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
            f"filename=\"segment.wav\"\r\nContent-Type: audio/wav\r\n\r\n"
        ).encode()
        + _wav_bytes(audio, sample_rate)
        + b"\r\n",
        f"--{boundary}--\r\n".encode(),
    ]
    request = urllib.request.Request(
        f"{base_url}/audio/transcriptions",
        data=b"".join(parts),
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if isinstance(payload, dict):
        return str(payload.get("text", "")).strip()
    return str(payload).strip()


def analyze_session(
    audio,
    sample_rate,
    recording_start,
    trials,
    model=None,
    language=None,
    stt_backend="whisper",
    voxtral_model="voxtral-mini-latest",
    beep=False,
):
    rows = []
    duration = len(audio) / sample_rate
    for index, trial in enumerate(trials):
        seg_start = max(0.0, trial["image_onset"] - recording_start)
        if index + 1 < len(trials):
            seg_end = trials[index + 1]["image_onset"] - recording_start
        else:
            seg_end = duration
        seg_end = min(max(seg_end, seg_start), duration)
        segment = audio[int(seg_start * sample_rate) : int(seg_end * sample_rate)]
        beep_onset = None
        if beep:
            beep_onset = detect_tone_onset(segment, sample_rate, config.BEEP_FREQUENCY)
            search_from = 0.0
            if beep_onset is not None:
                search_from = beep_onset + config.BEEP_DURATION_S + 0.05
            onset = detect_speech_onset(segment[int(search_from * sample_rate) :], sample_rate)
            if onset is not None:
                onset += search_from
            latency = (
                onset - beep_onset
                if onset is not None and beep_onset is not None
                else None
            )
        else:
            onset = detect_speech_onset(segment, sample_rate)
            latency = onset
        if stt_backend == "voxtral":
            transcript = transcribe_voxtral(
                segment, sample_rate, model=voxtral_model, language=language
            )
        elif model is not None:
            transcript = transcribe(model, segment, sample_rate, language)
        else:
            transcript = ""
        rows.append(
            {
                "trial": trial["trial"],
                "image": trial["image"],
                "correct_answer": trial["correct_answer"],
                "rt_s": trial["rt_s"] if trial["rt_s"] is not None else "",
                "timed_out": trial["timed_out"],
                "beep_onset_s": f"{beep_onset:.3f}" if beep_onset is not None else "",
                "speech_onset_s": f"{onset:.3f}" if onset is not None else "",
                "naming_latency_s": f"{latency:.3f}" if latency is not None else "",
                "transcript": transcript,
            }
        )
    return rows
