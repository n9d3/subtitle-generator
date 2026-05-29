import sys
from pathlib import Path
from typing import Callable

from faster_whisper import WhisperModel

from .srt import SubtitleEntry, render_srt, seconds_to_srt_timestamp

ProgressCallback = Callable[[int, float, float | None, str], None]


def transcribe_video_to_srt(
    video_path: Path,
    output_path: Path,
    model_size: str = "medium",
    language: str | None = None,
    progress_callback: ProgressCallback | None = None,
) -> Path:
    def status(message: str) -> None:
        if progress_callback:
            sys.stderr.write(message + "\n")
            sys.stderr.flush()

    status(f"Loading Whisper model ({model_size})...")
    model = WhisperModel(model_size, device="auto", compute_type="auto")
    status("Transcribing audio (progress appears after the first segment)...")
    segments, info = model.transcribe(str(video_path), language=language, vad_filter=True)
    duration = info.duration if info.duration and info.duration > 0 else None

    entries = []
    for index, segment in enumerate(segments, start=1):
        text = segment.text.strip()
        entries.append(
            SubtitleEntry(
                index=index,
                start=seconds_to_srt_timestamp(segment.start),
                end=seconds_to_srt_timestamp(segment.end),
                text=text,
            )
        )

        if progress_callback:
            progress_callback(index, segment.end, duration, text)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(render_srt(entries), encoding="utf-8")
    return output_path
