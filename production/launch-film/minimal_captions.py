"""Generate minimal, non-blocking captions aligned to the narration."""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

SHORT: list[str] = [
    "Two secrets.",
    "Fly.io Sprites",
    "A tenant types a limit",
    "Straight to the room",
    "Never on the desk",
    "Seal your side",
    "A landlord seals theirs",
    "Both stay sealed",
    "Then the room compares",
    "No numbers traded",
    "Do you overlap?",
    "Then it self-destructs",
    "Two secrets in. One answer out.",
]


def srt_time(seconds: float) -> str:
    millis = int(round(seconds * 1000))
    hours, millis = divmod(millis, 3_600_000)
    minutes, millis = divmod(millis, 60_000)
    secs, millis = divmod(millis, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def main() -> None:
    timing = json.loads((HERE / "timing.json").read_text(encoding="utf-8"))
    lines = timing["lines"]
    assert len(lines) == len(SHORT), (len(lines), len(SHORT))
    out: list[str] = []
    for idx, (item, text) in enumerate(zip(lines, SHORT), 1):
        start = float(item["start"])
        end = start + float(item["duration"])
        out.append(f"{idx}\n{srt_time(start)} --> {srt_time(end)}\n{text}\n")
    (HERE / "captions.srt").write_text("\n".join(out), encoding="utf-8")
    print("minimal captions:", len(SHORT))


if __name__ == "__main__":
    main()
