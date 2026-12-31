"""Generate narration (Windows SAPI), original synth bed, and exact SRT."""
from __future__ import annotations

import json
import subprocess
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
TMP = Path(r"C:\Users\USER\AppData\Local\Temp\opencode\mm-voice")
TMP.mkdir(parents=True, exist_ok=True)

LINES: list[str] = [
    "Two people. One number each. Neither says it out loud.",
    "This is The Middleman, a private go-between built on disposable Fly.io Sprites.",
    "A tenant opens a room and types a monthly rent limit.",
    "That number travels straight from the browser to the temporary room, sealed under a one-time ticket.",
    "The long-lived desk never receives it, never stores it, never logs it.",
    "You can tick conditions you care about, then seal your side so it cannot be changed.",
    "A landlord opens a one-time invite from another account and seals a limit of their own.",
    "Both limits stay sealed until the second side is in.",
    "Only then does the room compare them.",
    "No numbers are traded. No accounts share secrets.",
    "The room reports just one answer: do your limits overlap?",
    "Then it destroys itself. Visit the Sprite afterwards, and all you get is a 404.",
    "The Middleman. Two secrets in. One answer out. No peeking across.",
]

VOICE = "Microsoft David Desktop"
RATE = -1
GAP = 0.7


def srt_time(seconds: float) -> str:
    millis = int(round(seconds * 1000))
    hours, millis = divmod(millis, 3_600_000)
    minutes, millis = divmod(millis, 60_000)
    secs, millis = divmod(millis, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def read_wav(path: Path) -> tuple[int, np.ndarray]:
    with wave.open(str(path), "rb") as wf:
        sr = wf.getframerate()
        channels = wf.getnchannels()
        width = wf.getsampwidth()
        raw = wf.readframes(wf.getnframes())
    if width != 2:
        raise ValueError(f"unexpected sample width {width}")
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    if channels > 1:
        arr = arr.reshape(-1, channels).mean(axis=1)
    return sr, arr


def synth_line(text: str, path: Path) -> None:
    escaped = text.replace("'", "''")
    ps = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"$s.SelectVoice('{VOICE}'); "
        f"$s.Rate = {RATE}; "
        f"$s.SetOutputToWaveFile('{path}'); "
        f"$s.Speak('{escaped}'); "
        "$s.Dispose()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)


def make_narration() -> tuple[Path, list[dict[str, object]]]:
    sr = 22050
    pieces: list[np.ndarray] = []
    timing: list[dict[str, object]] = []
    cursor = 0.8
    for idx, text in enumerate(LINES, 1):
        wav_path = TMP / f"line_{idx:02d}.wav"
        synth_line(text, wav_path)
        line_sr, arr = read_wav(wav_path)
        if line_sr != sr:
            x = np.arange(len(arr)) * (sr / line_sr)
            arr = np.interp(x, np.arange(len(arr)), arr)
        duration = len(arr) / sr
        pieces.append(np.zeros(int(GAP * sr), dtype=np.float64))
        pieces.append(arr)
        timing.append({"text": text, "start": cursor, "duration": duration})
        cursor += GAP + duration
    tail = np.zeros(int(1.5 * sr), dtype=np.float64)
    pieces.append(tail)
    combined = np.concatenate(pieces)
    peak = max(1e-6, float(np.max(np.abs(combined))))
    combined = combined / peak * 0.9
    out = HERE / "narration.wav"
    with wave.open(str(out), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(np.int16(np.clip(combined, -1, 1) * 32767).tobytes())
    return out, timing


def make_music(duration: float) -> Path:
    sr = 22050
    n = int(duration * sr)
    t = np.arange(n, dtype=np.float64) / sr
    freqs = [146.83, 220.0, 293.66, 329.63]
    pad = np.zeros(n, dtype=np.float64)
    for i, f in enumerate(freqs):
        detune = 1.0 + 0.002 * np.sin(2 * math.pi * (0.05 + 0.01 * i) * t)
        phase = 2 * math.pi * f * detune * t
        amp = 0.16 / (1 + i * 0.55)
        swell = 0.65 + 0.35 * np.sin(2 * math.pi * 0.035 * t + i)
        pad += amp * swell * (np.sin(phase) + 0.25 * np.sin(2 * phase))
    pulse = np.exp(-((t % 2.0) * 3.2)) * np.sin(2 * math.pi * 73.42 * t) * 0.06
    fade = np.minimum(1.0, t / 2.5) * np.minimum(1.0, (duration - t) / 3.0)
    mix = (pad + pulse) * np.clip(fade, 0.0, 1.0)
    peak = max(1e-6, float(np.max(np.abs(mix))))
    mix = mix / peak * 0.10
    out = HERE / "music.wav"
    with wave.open(str(out), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(np.int16(np.clip(mix, -1, 1) * 32767).tobytes())
    return out


import math


def main() -> None:
    _, timing = make_narration()
    total = max(float(item["start"]) + float(item["duration"]) for item in timing) + 2.0
    make_music(total + 5.0)
    (HERE / "timing.json").write_text(
        json.dumps({"duration": total, "lines": timing}, indent=2), encoding="utf-8"
    )
    srt: list[str] = []
    for idx, item in enumerate(timing, 1):
        start = float(item["start"])
        end = start + float(item["duration"])
        srt.append(f"{idx}\n{srt_time(start)} --> {srt_time(end)}\n{item['text']}\n")
    (HERE / "captions.srt").write_text("\n".join(srt), encoding="utf-8")
    print(f"narration {total:.1f}s, {len(timing)} lines")


if __name__ == "__main__":
    main()
