from __future__ import annotations

from dataclasses import dataclass
import re


@dataclass
class SubtitleEntry:
    index: int
    start: str
    end: str
    text: str


_TIMING_RE = re.compile(
    r"(?P<start>\d{2}:\d{2}:\d{2},\d{3})\s+-->\s+(?P<end>\d{2}:\d{2}:\d{2},\d{3})"
)


def parse_srt(content: str) -> list[SubtitleEntry]:
    entries: list[SubtitleEntry] = []
    blocks = re.split(r"\n\s*\n", content.strip())

    for block in blocks:
        lines = [line.rstrip() for line in block.splitlines() if line.strip()]
        if len(lines) < 3:
            continue

        try:
            index = int(lines[0])
        except ValueError:
            continue

        timing = _TIMING_RE.match(lines[1])
        if not timing:
            continue

        entries.append(
            SubtitleEntry(
                index=index,
                start=timing.group("start"),
                end=timing.group("end"),
                text="\n".join(lines[2:]),
            )
        )

    return entries


def render_srt(entries: list[SubtitleEntry]) -> str:
    blocks = []
    for position, entry in enumerate(entries, start=1):
        blocks.append(f"{position}\n{entry.start} --> {entry.end}\n{entry.text.strip()}")
    return "\n\n".join(blocks) + "\n"


def seconds_to_srt_timestamp(seconds: float) -> str:
    total_ms = max(0, round(seconds * 1000))
    hours, remainder = divmod(total_ms, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, milliseconds = divmod(remainder, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{milliseconds:03}"
