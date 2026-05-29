import sys
from pathlib import Path

import typer

from .corrector import correct_srt_with_glossary
from .ppt_terms import extract_terms_from_ppt
from .transcribe import transcribe_video_to_srt

app = typer.Typer(help="Generate and correct subtitles with PPT terminology.")


def _default_pipeline_output_dir(video: Path) -> Path:
    return Path("output") / video.stem


def _show_transcribe_progress(index: int, current: float, duration: float | None, text: str) -> None:
    preview = text.replace("\n", " ")[:40]
    if duration:
        percent = min(100.0, current / duration * 100)
        message = f"\rTranscribing: {percent:5.1f}% ({current:,.0f}s / {duration:,.0f}s), segment {index}: {preview}"
    else:
        message = f"\rTranscribing: {current:,.0f}s, segment {index}: {preview}"

    sys.stderr.write(message.ljust(100))
    sys.stderr.flush()


@app.command()
def transcribe(
    video: Path = typer.Argument(..., exists=True, readable=True, help="Input video or audio file."),
    output: Path = typer.Option(Path("output/raw.srt"), "--output", "-o", help="Generated SRT path."),
    whisper_model: str = typer.Option("medium", "--whisper-model", help="faster-whisper model size."),
    language: str | None = typer.Option(None, "--language", help="Optional language code, e.g. zh, en, ja."),
) -> None:
    result = transcribe_video_to_srt(video, output, whisper_model, language, _show_transcribe_progress)
    typer.echo()
    typer.echo(f"Created {result}")


@app.command("extract-terms")
def extract_terms(
    ppt: Path = typer.Argument(..., exists=True, readable=True, help="Input PPT/PPTX file."),
    output: Path = typer.Option(Path("output/glossary.json"), "--output", "-o", help="Glossary JSON path."),
    model: str | None = typer.Option(None, "--model", help="OpenAI model for terminology extraction."),
) -> None:
    result = extract_terms_from_ppt(ppt, output, model)
    typer.echo(f"Created {result}")


@app.command("correct-srt")
def correct_srt(
    srt: Path = typer.Argument(..., exists=True, readable=True, help="Input SRT file."),
    glossary: Path = typer.Argument(..., exists=True, readable=True, help="Glossary JSON from extract-terms."),
    output: Path = typer.Option(Path("output/corrected.srt"), "--output", "-o", help="Corrected SRT path."),
    model: str | None = typer.Option(None, "--model", help="OpenAI model for correction."),
    batch_size: int = typer.Option(30, "--batch-size", min=1, max=100, help="Subtitles corrected per AI request."),
) -> None:
    result = correct_srt_with_glossary(srt, glossary, output, model, batch_size)
    typer.echo(f"Created {result}")


@app.command()
def pipeline(
    video: Path = typer.Argument(..., exists=True, readable=True, help="Input video or audio file."),
    ppt: Path = typer.Argument(..., exists=True, readable=True, help="Input PPT/PPTX file."),
    output_dir: Path | None = typer.Option(
        None,
        "--output-dir",
        "-o",
        help="Pipeline output directory. Defaults to output/<video filename>.",
    ),
    whisper_model: str = typer.Option("medium", "--whisper-model", help="faster-whisper model size."),
    language: str | None = typer.Option(None, "--language", help="Optional language code, e.g. zh, en, ja."),
    model: str | None = typer.Option(None, "--model", help="OpenAI model for terminology extraction and correction."),
    correction_batch_size: int = typer.Option(
        50,
        "--correction-batch-size",
        min=1,
        max=100,
        help="Subtitle segments corrected per AI request after Whisper finishes.",
    ),
) -> None:
    output_dir = output_dir or _default_pipeline_output_dir(video)
    output_dir.mkdir(parents=True, exist_ok=True)
    typer.echo("Extracting terminology from PPT...")
    glossary = extract_terms_from_ppt(ppt, output_dir / "glossary.json", model)
    raw_srt = transcribe_video_to_srt(
        video,
        output_dir / "raw.srt",
        whisper_model,
        language,
        _show_transcribe_progress,
    )
    typer.echo()
    typer.echo("Correcting subtitles after transcription...")
    corrected_srt = correct_srt_with_glossary(
        raw_srt,
        glossary,
        output_dir / "corrected.srt",
        model,
        correction_batch_size,
    )

    typer.echo(f"Raw subtitles: {raw_srt}")
    typer.echo(f"Glossary: {glossary}")
    typer.echo(f"Corrected subtitles: {corrected_srt}")


if __name__ == "__main__":
    app()
