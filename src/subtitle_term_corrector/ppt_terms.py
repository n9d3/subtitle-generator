from __future__ import annotations

import json
from pathlib import Path

from pptx import Presentation

from .config import get_default_model, get_openai_client


def extract_ppt_text(ppt_path: Path) -> str:
    presentation = Presentation(str(ppt_path))
    chunks: list[str] = []

    for slide_number, slide in enumerate(presentation.slides, start=1):
        slide_lines: list[str] = []
        for shape in slide.shapes:
            if hasattr(shape, "text") and shape.text.strip():
                slide_lines.append(shape.text.strip())
        if slide_lines:
            chunks.append(f"[Slide {slide_number}]\n" + "\n".join(slide_lines))

    return "\n\n".join(chunks)


def extract_terms_from_ppt(
    ppt_path: Path,
    output_path: Path,
    model: str | None = None,
) -> Path:
    ppt_text = extract_ppt_text(ppt_path)
    if not ppt_text.strip():
        raise RuntimeError(f"No text was found in {ppt_path}.")

    client = get_openai_client()
    response = client.chat.completions.create(
        model=model or get_default_model(),
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": (
                    "You extract domain terminology and proper nouns from National Taiwan University course presentation text. "
                    "Return strict JSON with a single key named terms. Each item must include "
                    "term, aliases, category, definition, and notes. Use Traditional Chinese when useful. "
                    "Pay special attention to instructor names, guest speaker names, author names, course titles, "
                    "department names, school names, campus units, book/article titles, and likely ASR-confused words."
                ),
            },
            {
                "role": "user",
                "content": (
                    "Extract professional terms, Taiwan university-related proper nouns, names, abbreviations, "
                    "course-specific vocabulary, and likely ASR-confused words "
                    "from this PPT text:\n\n"
                    f"{ppt_text}"
                ),
            },
        ],
    )

    content = response.choices[0].message.content or "{}"
    glossary = json.loads(content)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(glossary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return output_path
