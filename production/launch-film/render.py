"""Assemble the real-site recording, narration, music and burned captions into the launch MP4."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import imageio_ffmpeg

HERE = Path(__file__).resolve().parent
FF = imageio_ffmpeg.get_ffmpeg_exe()
SHOTS = json.loads((HERE / "shots.json").read_text(encoding="utf-8"))
A = next(p for p in (HERE / "raw").glob("*.webm") if p.stat().st_size > 20_000_000)
B = next(p for p in (HERE / "raw").glob("*.webm") if p != A)
OUT = HERE / "middleman-launch.mp4"
SRT = HERE / "captions.srt"

# Edit decision list: (source, start, end) — real footage from live site only.
# A: 0-41.5 hero -> create -> ready -> A typed/sealed.
# B: 42.5-58.5 invite -> B typed/sealed.
# A: 58-72 verdict -> 404 -> gone.
# A: 0-9 hero replay as closing brand shot.
CLIPS: list[tuple[Path, float, float]] = [
    (A, 0.0, 41.5),
    (B, 42.5, 58.5),
    (A, 58.0, 72.0),
    (A, 0.0, 9.0),
]


def sec(t: float) -> str:
    return f"{t:.3f}"


def main() -> None:
    inputs: list[str] = []
    for path, start, end in CLIPS:
        inputs += ["-i", str(path)]
    filters: list[str] = []
    concat_parts: list[str] = []
    for idx, (_, start, end) in enumerate(CLIPS):
        filters.append(
            f"[{idx}:v]trim=start={sec(start)}:end={sec(end)},setpts=PTS-STARTPTS,"
            f"fps=30,scale=1920:1080:flags=lanczos,setsar=1[v{idx}]"
        )
        concat_parts.append(f"[v{idx}]")
    filters.append(
        "".join(concat_parts)
        + f"concat=n={len(CLIPS)}:v=1:a=0,"
        "unsharp=5:5:0.7:5:5:0.0,format=yuv420p[base]"
    )
    srt_path = str(SRT).replace("\\", "/").replace(":", "\\:")
    filters.append(
        f"[base]subtitles='{srt_path}':force_style='FontName=Arial,FontSize=19,"
        "PrimaryColour=&H000C0D10,OutlineColour=&H00F6F7F9,BackColour=&H00000000,"
        "BorderStyle=1,Outline=1,Shadow=0,Alignment=2,MarginV=26'[captioned]"
    )

    narration = HERE / "narration.wav"
    music = HERE / "music.wav"
    inputs += ["-i", str(narration), "-i", str(music)]
    filters.append(
        f"[{len(CLIPS)}:a]volume=1.0[nar];[{len(CLIPS) + 1}:a]volume=0.35,afade=t=in:st=0:d=2,"
        "afade=t=out:st=78:d=8[mus];[nar][mus]amix=inputs=2:duration=first:dropout_transition=2,"
        "aresample=44100,aformat=channel_layouts=stereo[aout]"
    )

    filter_expr = ";\n".join(filters)

    cmd = [
        FF,
        "-y",
        *inputs,
        "-filter_complex",
        filter_expr,
        "-map",
        "[captioned]",
        "-map",
        "[aout]",
        "-t",
        "86.5",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        "-r",
        "30",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "44100",
        "-ac",
        "2",
        "-movflags",
        "+faststart",
        str(OUT),
    ]
    print("rendering", OUT)
    subprocess.run(cmd, check=True)
    print("size MB", round(OUT.stat().st_size / 1_048_576, 2))
    probe = subprocess.run(
        [FF, "-i", str(OUT)], capture_output=True, text=True, errors="replace"
    )
    for line in probe.stderr.splitlines():
        if "Duration:" in line or "Stream #0:0" in line or "Stream #0:1" in line:
            print(line.strip())


if __name__ == "__main__":
    main()
