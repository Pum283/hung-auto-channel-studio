from __future__ import annotations

import asyncio
import math
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path

import edge_tts
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BGM_DIR = PROJECT_ROOT / "assets" / "bgm"
SFX_DIR = PROJECT_ROOT / "assets" / "sfx"


@dataclass
class WordTiming:
    text: str
    start: float
    end: float


@dataclass
class SpeechResult:
    audio_path: Path
    duration: float
    words: list[WordTiming]


def _estimate_word_timings(text: str, duration: float) -> list[WordTiming]:
    tokens = [t for t in text.strip().split() if t]
    if not tokens:
        return []
    weights = [max(len(t), 1) for t in tokens]
    total_w = sum(weights)
    t_cur = 0.0
    out: list[WordTiming] = []
    for tok, w in zip(tokens, weights):
        seg = duration * (w / total_w)
        out.append(WordTiming(text=tok, start=t_cur, end=t_cur + seg))
        t_cur += seg
    return out


def probe_duration_ffmpeg(ffmpeg_exe: str, media_path: Path) -> float:
    proc = subprocess.run(
        [ffmpeg_exe, "-i", str(media_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )
    for line in proc.stderr.splitlines():
        if "Duration:" in line:
            part = line.split("Duration:", 1)[1].split(",", 1)[0].strip()
            hms = part.split(":")
            if len(hms) == 3:
                return int(hms[0]) * 3600 + int(hms[1]) * 60 + float(hms[2])
    return 0.0


async def _synthesize_edge_async(
    text: str,
    out_mp3: Path,
    voice: str,
    rate: str = "+8%",
    pitch: str = "+0Hz",
) -> list[WordTiming]:
    try:
        comm = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    except TypeError:
        comm = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch)

    words: list[WordTiming] = []
    audio_chunks: list[bytes] = []
    async for chunk in comm.stream():
        ctype = chunk.get("type")
        if ctype == "audio":
            audio_chunks.append(chunk["data"])
        elif ctype == "WordBoundary":
            offset_sec = chunk["offset"] / 10_000_000.0
            dur_sec = chunk["duration"] / 10_000_000.0
            word_txt = (chunk.get("text") or "").strip()
            if word_txt:
                words.append(WordTiming(text=word_txt, start=offset_sec, end=offset_sec + dur_sec))

    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    out_mp3.write_bytes(b"".join(audio_chunks))
    return words


def _synthesize_sapi_offline(text: str, out_wav: Path) -> None:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    escaped_text = text.replace("'", "''")
    escaped_path = str(out_wav).replace("'", "''")
    ps_script = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"$s.SetOutputToWaveFile('{escaped_path}'); "
        f"$s.Speak('{escaped_text}'); "
        "$s.Dispose();"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], check=True)


def synthesize_speech(
    text: str,
    out_path_stem: Path,
    ffmpeg_exe: str,
    voice: str = "vi-VN-NamMinhNeural",
    rate: str = "+8%",
    pitch: str = "+0Hz",
) -> SpeechResult:
    import os
    import time

    out_mp3 = out_path_stem.with_suffix(".mp3")
    words: list[WordTiming] = []
    audio_file = out_mp3
    last_err: Exception | None = None

    for attempt in range(1, 6):
        try:
            words = asyncio.run(_synthesize_edge_async(text, out_mp3, voice=voice, rate=rate, pitch=pitch))
            if not out_mp3.exists() or out_mp3.stat().st_size < 100:
                raise RuntimeError("Empty audio from edge-tts")
            last_err = None
            break
        except Exception as e:
            last_err = e
            time.sleep(1.5 * attempt)

    if last_err is not None:
        if os.name == "nt":
            audio_file = out_path_stem.with_suffix(".wav")
            _synthesize_sapi_offline(text, audio_file)
            words = []
        else:
            raise RuntimeError(f"edge-tts failed after 5 retries on Linux Cloud: {last_err}") from last_err

    duration = probe_duration_ffmpeg(ffmpeg_exe, audio_file)
    if duration <= 0.05:
        duration = max(1.5, len(text.split()) * 0.32)

    if not words:
        words = _estimate_word_timings(text, duration)

    return SpeechResult(audio_path=audio_file, duration=duration, words=words)


def extract_voice_envelope(ffmpeg_exe: str, audio_path: Path, total_duration: float, fps: int = 30) -> list[float]:
    """Return normalized [0..1] per-frame RMS voice loudness for real-time visual equalizer."""
    sr = 8000
    proc = subprocess.run(
        [ffmpeg_exe, "-i", str(audio_path), "-f", "s16le", "-ac", "1", "-ar", str(sr), "-"],
        capture_output=True,
    )
    total_frames = max(1, int(math.ceil(total_duration * fps)))
    if proc.returncode != 0 or not proc.stdout:
        return [0.2] * total_frames

    pcm = np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    spf = max(1, int(sr / fps))
    env = []
    for f in range(total_frames):
        seg = pcm[f * spf : (f + 1) * spf]
        if len(seg) == 0:
            env.append(0.0)
        else:
            rms = float(np.sqrt(np.mean(seg * seg)))
            env.append(min(1.0, rms * 4.5))
    # Smooth slightly for fluid bar motion
    smoothed = []
    prev = 0.0
    for val in env:
        cur = prev * 0.45 + val * 0.55
        smoothed.append(round(cur, 3))
        prev = cur
    return smoothed


def _save_wav_np(path: Path, arr: np.ndarray, sr: int = 44100) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(arr, -0.98, 0.98)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def _generate_modern_beat(path: Path, duration_sec: float = 64.0, sr: int = 44100, bpm: float = 112.0) -> None:
    """Modern dark-tech / finance Shorts beat: tight kick, crisp snare/clap, 16th hi-hat, sub-bass & synth pad."""
    n = int(duration_sec * sr)
    t = np.arange(n, dtype=np.float64) / sr
    beat_sec = 60.0 / bpm
    step_sec = beat_sec / 4.0  # 16th note
    mix = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(42)

    # 1. Warm sidechained minor synth chords (Cm9 -> Abmaj7 -> Fm9 -> G7sus4)
    chords = [
        (130.81, 155.56, 196.00, 233.08, 293.66),
        (103.83, 130.81, 155.56, 196.00, 246.94),
        (87.31, 103.83, 130.81, 155.56, 196.00),
        (98.00, 130.81, 146.83, 174.61, 220.00),
    ]
    bar_sec = beat_sec * 4.0
    pad = np.zeros(n, dtype=np.float64)
    bass = np.zeros(n, dtype=np.float64)
    for bar_i in range(int(math.ceil(duration_sec / bar_sec))):
        st = int(bar_i * bar_sec * sr)
        en = min(n, int((bar_i + 1) * bar_sec * sr))
        if st >= n:
            break
        lt = t[st:en] - bar_i * bar_sec
        ch = chords[bar_i % len(chords)]
        seg_pad = np.zeros(en - st, dtype=np.float64)
        for f in ch:
            seg_pad += np.sin(2.0 * np.pi * f * lt) * 0.14
            seg_pad += np.sin(2.0 * np.pi * (f * 2.0) * lt) * 0.03
        # Smooth chord envelope + rhythmic sidechain duck on every kick
        beat_phase = (lt % beat_sec) / beat_sec
        sidechain = 0.45 + 0.55 * np.minimum(1.0, beat_phase * 2.6)
        pad[st:en] = seg_pad * sidechain

        # Deep sub-bass groove on root note
        root = ch[0] * 0.5
        bass_env = np.exp(-((lt % (beat_sec * 2.0)) * 2.2))
        bass[st:en] = np.sin(2.0 * np.pi * root * lt) * bass_env * 0.34

    mix += pad * 0.55 + bass * 0.65

    # 2. Drum pattern (16-step bar)
    kick_steps = {0, 6, 8, 10}
    snare_steps = {4, 12}
    total_steps = int(duration_sec / step_sec)

    # Prebuild one-shot drum samples
    k_len = int(0.18 * sr)
    kt = np.arange(k_len) / sr
    k_freq = 48.0 + 115.0 * np.exp(-kt * 32.0)
    kick_smp = np.sin(2.0 * np.pi * np.cumsum(k_freq) / sr) * np.exp(-kt * 16.0) * 0.62

    s_len = int(0.14 * sr)
    st_arr = np.arange(s_len) / sr
    snare_smp = (
        rng.normal(0, 1, s_len) * np.exp(-st_arr * 26.0) * 0.22
        + np.sin(2.0 * np.pi * 195.0 * st_arr) * np.exp(-st_arr * 32.0) * 0.18
    )

    h_len = int(0.045 * sr)
    ht = np.arange(h_len) / sr
    # High-pass noise via first difference
    raw_h = rng.normal(0, 1, h_len + 1)
    hat_smp = np.diff(raw_h) * np.exp(-ht * 68.0) * 0.09

    for step_i in range(total_steps):
        pos = int(step_i * step_sec * sr)
        st_in_bar = step_i % 16
        if st_in_bar in kick_steps:
            e = min(n, pos + k_len)
            mix[pos:e] += kick_smp[: e - pos]
        if st_in_bar in snare_steps:
            e = min(n, pos + s_len)
            mix[pos:e] += snare_smp[: e - pos]
        if st_in_bar % 2 == 0 or st_in_bar in {7, 15}:
            vel = 1.0 if st_in_bar % 4 == 2 else 0.55
            e = min(n, pos + h_len)
            mix[pos:e] += hat_smp[: e - pos] * vel

    # Soft fade in/out & soft saturation
    fade_in = np.minimum(1.0, t / 0.6)
    fade_out = np.minimum(1.0, (duration_sec - t) / 1.2)
    mix = np.tanh(mix * 1.1) * fade_in * fade_out * 0.72
    _save_wav_np(path, mix, sr=sr)


def _generate_sfx_pack() -> dict[str, Path]:
    sr = 44100
    rng = np.random.default_rng(7)
    paths = {
        "boom": SFX_DIR / "sfx_boom.wav",
        "whoosh": SFX_DIR / "sfx_whoosh.wav",
        "pop": SFX_DIR / "sfx_pop.wav",
        "ding": SFX_DIR / "sfx_ding.wav",
        "shutter": SFX_DIR / "sfx_shutter.wav",
        "marker": SFX_DIR / "sfx_marker.wav",
        "ping": SFX_DIR / "sfx_ping.wav",
        "radar": SFX_DIR / "sfx_radar.wav",
    }

    if not paths["boom"].exists():
        dur = 0.75
        t = np.arange(int(dur * sr)) / sr
        freq = 36.0 + 78.0 * np.exp(-t * 9.5)
        sig = np.sin(2.0 * np.pi * np.cumsum(freq) / sr) * np.exp(-t * 4.2) * 0.85
        sig += rng.normal(0, 1, len(t)) * np.exp(-t * 24.0) * 0.14
        _save_wav_np(paths["boom"], np.tanh(sig * 1.3) * 0.8, sr)

    if not paths["whoosh"].exists():
        dur = 0.36
        t = np.arange(int(dur * sr)) / sr
        env = np.sin(np.pi * (t / dur)) ** 1.8
        noise = rng.normal(0, 1, len(t))
        # Simple sweeping resonant modulation
        carrier = np.sin(2.0 * np.pi * (180.0 + 620.0 * (t / dur)) * t)
        sig = (noise * 0.32 + noise * carrier * 0.45) * env
        # Gentle moving average low-pass for smooth air swoosh
        kernel = np.ones(12) / 12.0
        sig = np.convolve(sig, kernel, mode="same")
        _save_wav_np(paths["whoosh"], sig * 0.75, sr)

    if not paths["pop"].exists():
        dur = 0.11
        t = np.arange(int(dur * sr)) / sr
        freq = 340.0 + 680.0 * (1.0 - t / dur)
        sig = np.sin(2.0 * np.pi * np.cumsum(freq) / sr) * np.exp(-t * 36.0) * 0.65
        _save_wav_np(paths["pop"], sig, sr)

    if not paths["ding"].exists():
        dur = 0.52
        t = np.arange(int(dur * sr)) / sr
        sig = (
            np.sin(2.0 * np.pi * 1046.5 * t) * 0.5
            + np.sin(2.0 * np.pi * 1567.98 * t) * 0.3
            + np.sin(2.0 * np.pi * 2093.0 * t) * 0.15
        ) * np.exp(-t * 6.5)
        _save_wav_np(paths["ding"], sig * 0.65, sr)

    if not paths["shutter"].exists():
        dur = 0.12
        t = np.arange(int(dur * sr)) / sr
        click1 = rng.normal(0, 1, len(t)) * np.exp(-t * 85.0) * 0.55
        t2 = np.maximum(0.0, t - 0.045)
        click2 = np.where(t >= 0.045, rng.normal(0, 1, len(t)) * np.exp(-t2 * 95.0) * 0.45, 0.0)
        _save_wav_np(paths["shutter"], click1 + click2, sr)

    if not paths["marker"].exists():
        dur = 0.42
        t = np.arange(int(dur * sr)) / sr
        env = np.sin(np.pi * (t / dur)) ** 1.2
        raw = rng.normal(0, 1, len(t))
        # Band-textured scratchy highlighter feel
        mod = 0.65 + 0.35 * np.sin(2.0 * np.pi * 28.0 * t)
        sig = np.convolve(raw * mod, np.ones(18) / 18.0, mode="same") * env * 0.48
        _save_wav_np(paths["marker"], sig, sr)

    if not paths["ping"].exists():
        dur = 0.28
        t = np.arange(int(dur * sr)) / sr
        sig = (
            np.sin(2.0 * np.pi * 1396.9 * t) * 0.6
            + np.sin(2.0 * np.pi * 2093.0 * t) * 0.35
        ) * np.exp(-t * 12.0)
        _save_wav_np(paths["ping"], sig * 0.6, sr)

    if not paths["radar"].exists():
        dur = 0.85
        t = np.arange(int(dur * sr)) / sr
        sig = (
            np.sin(2.0 * np.pi * 1180.0 * t) * 0.7
            + np.sin(2.0 * np.pi * 2360.0 * t) * 0.15
        ) * np.exp(-t * 4.5)
        _save_wav_np(paths["radar"], sig * 0.58, sr)

    return paths


def ensure_default_audio_assets() -> dict[str, Path]:
    BGM_DIR.mkdir(parents=True, exist_ok=True)
    SFX_DIR.mkdir(parents=True, exist_ok=True)
    beat_path = BGM_DIR / "beat_modern_112bpm.wav"
    if not beat_path.exists():
        _generate_modern_beat(beat_path)
    sfx = _generate_sfx_pack()
    return {"bgm": beat_path, **sfx}


def _read_wav_mono(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "r") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        frames = wf.readframes(wf.getnframes())
    arr = np.frombuffer(frames, dtype=np.int16).astype(np.float64) / 32768.0
    if ch > 1:
        arr = arr.reshape(-1, ch).mean(axis=1)
    return arr, sr


def build_sfx_track(sfx_events: list[tuple[float, str, float]], total_duration: float, out_wav: Path) -> Path:
    """Render all timeline SFX events (timestamp_sec, sfx_name, gain) onto a single synced WAV track."""
    sr = 44100
    assets = ensure_default_audio_assets()
    buf = np.zeros(int(math.ceil(total_duration * sr)) + sr, dtype=np.float64)
    cache: dict[str, np.ndarray] = {}

    for ts, name, gain in sfx_events:
        if name not in assets or ts < 0 or ts >= total_duration:
            continue
        if name not in cache:
            smp, _ = _read_wav_mono(assets[name])
            cache[name] = smp
        smp = cache[name]
        pos = int(ts * sr)
        end = min(len(buf), pos + len(smp))
        buf[pos:end] += smp[: end - pos] * gain

    buf = buf[: int(math.ceil(total_duration * sr))]
    _save_wav_np(out_wav, buf, sr=sr)
    return out_wav
