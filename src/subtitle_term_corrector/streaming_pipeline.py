from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Callable, Any

from faster_whisper import WhisperModel

from .config import get_openai_client
from .corrector import correct_entries_with_glossary
from .srt import SubtitleEntry, render_srt, seconds_to_srt_timestamp

ProgressCallback = Callable[[int, float, float | None, str], None]
CorrectionCallback = Callable[[list[SubtitleEntry], list[SubtitleEntry]], None]


def transcribe_and_correct_in_batches(
    video_path: Path,
    glossary_path: Path,
    raw_output_path: Path,
    corrected_output_path: Path,
    model_size: str = "medium",
    language: str | None = None,
    correction_model: str | None = None,
    correction_batch_size: int = 10,
    progress_callback: ProgressCallback | None = None,
    correction_callback: CorrectionCallback | None = None,
) -> tuple[Path, Path]:
    if correction_batch_size < 1:
        raise ValueError("correction_batch_size must be at least 1.")

    glossary: dict[str, Any] = json.loads(glossary_path.read_text(encoding="utf-8"))
    client = get_openai_client()

    raw_output_path.parent.mkdir(parents=True, exist_ok=True)
    corrected_output_path.parent.mkdir(parents=True, exist_ok=True)
    raw_entries: list[SubtitleEntry] = []
    corrected_entries: list[SubtitleEntry] = []
    pending_entries: list[SubtitleEntry] = []

    def status(message: str) -> None:
        if progress_callback:
            sys.stderr.write(message + "\n")
            sys.stderr.flush()

    def write_raw() -> None:
        raw_output_path.write_text(render_srt(raw_entries), encoding="utf-8")

    def write_corrected() -> None:
        corrected_output_path.write_text(render_srt(corrected_entries), encoding="utf-8")

    def flush_pending() -> None:
        if not pending_entries:
            return

        raw_batch = list(pending_entries)
        corrected_batch = correct_entries_with_glossary(
            raw_batch,
            glossary,
            correction_model,
            client,
        )
        corrected_entries.extend(corrected_batch)
        pending_entries.clear()
        write_corrected()

        if correction_callback:
            correction_callback(raw_batch, corrected_batch)

    status(f"Loading Whisper model ({model_size})...")
    model = WhisperModel(model_size, device="auto", compute_type="auto")
    status("Transcribing audio and correcting each subtitle batch...")
    segments, info = model.transcribe(str(video_path), language=language, vad_filter=True)
    duration = info.duration if info.duration and info.duration > 0 else None

    for index, segment in enumerate(segments, start=1):
        text = segment.text.strip()
        entry = SubtitleEntry(
            index=index,
            start=seconds_to_srt_timestamp(segment.start),
            end=seconds_to_srt_timestamp(segment.end),
            text=text,
        )
        raw_entries.append(entry)
        pending_entries.append(entry)
        write_raw()

        if progress_callback:
            progress_callback(index, segment.end, duration, text)

        if len(pending_entries) >= correction_batch_size:
            flush_pending()

    flush_pending()
    write_raw()
    write_corrected()
    return raw_output_path, corrected_output_path
