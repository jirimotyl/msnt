import numpy as np

TARGET_SAMPLE_RATE = 16000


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


def analyze_session(audio, sample_rate, recording_start, trials, model=None, language="cs"):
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
        onset = detect_speech_onset(segment, sample_rate)
        transcript = transcribe(model, segment, sample_rate, language) if model is not None else ""
        rows.append(
            {
                "trial": trial["trial"],
                "image": trial["image"],
                "correct_answer": trial["correct_answer"],
                "rt_s": trial["rt_s"] if trial["rt_s"] is not None else "",
                "timed_out": trial["timed_out"],
                "speech_onset_s": f"{onset:.3f}" if onset is not None else "",
                "naming_latency_s": f"{onset:.3f}" if onset is not None else "",
                "transcript": transcript,
            }
        )
    return rows
