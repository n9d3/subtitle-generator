from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from openai import OpenAI

from .config import get_default_model, get_openai_client
from .srt import SubtitleEntry, parse_srt, render_srt


def _chunks(entries: list[SubtitleEntry], size: int) -> list[list[SubtitleEntry]]:
    return [entries[index : index + size] for index in range(0, len(entries), size)]


def correct_entries_with_glossary(
    entries: list[SubtitleEntry],
    glossary: dict[str, Any],
    model: str | None = None,
    client: OpenAI | None = None,
) -> list[SubtitleEntry]:
    if not entries:
        return []

    openai_client = client or get_openai_client()
    payload = [{"index": entry.index, "text": entry.text} for entry in entries]
    response = openai_client.chat.completions.create(
        model=model or get_default_model(),
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": (
                        "You conservatively correct subtitles for National Taiwan University course or lecture videos "
                        "using Traditional Chinese. "
                        "The glossary is reference material only; do not force glossary terms into subtitles. "
                        "Only change text when the original is clearly wrong, such as a typo, homophone, product name, "
                        "proper noun, abbreviation, or obvious speech-recognition error. "
                        "Pay close attention to NTU-related proper nouns: instructor names, guest speaker names, "
                        "author names, course titles, department names, school names, campus units, and reading titles. "
                        "Correct a person or institution name only when the glossary or nearby context strongly supports it. "
                        "Do not invent names or replace a plausible name with an unrelated glossary term. "
                        "Do not replace correct generic wording with a more technical glossary term. "
                        "Preserve the original meaning, wording style, sentence length, punctuation style, and line breaks. "
                        "If a subtitle is already acceptable, omit it from the corrections array. "
                        "For example, do not change '社會的風貌' to '社會體系的風貌' unless the audio/context clearly says '社會體系'. "
                        "Do fix clear typo-like mistakes such as '尖瑟的名詞' to '艱澀的名詞'. "
                        "Return strict JSON with key corrections, an array of changed objects containing index and text only."
                ),
            },
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "video_context": (
                            "These subtitles are from National Taiwan University (台大 / 國立臺灣大學) "
                            "course or lecture videos. Correct obvious mistakes in teacher names, "
                            "speaker names, author names, course names, department names, campus units, "
                            "and other NTU-related proper nouns when supported by the glossary or context."
                        ),
                        "instructions": [
                            "Prioritize correcting wrong characters and obvious ASR mistakes.",
                            "Use the NTU course context to catch likely wrong names and academic proper nouns.",
                            "Prefer names and titles found in the glossary or PPT-derived context.",
                            "Use glossary terms only when the subtitle already appears to be trying to say that term.",
                            "Do not add glossary terms that introduce new meaning.",
                            "Do not invent missing names or make uncertain name corrections.",
                            "Return only subtitles that need changes; leave correct subtitles omitted.",
                        ],
                        "glossary": glossary,
                        "subtitles": payload,
                    },
                    ensure_ascii=False,
                ),
            },
        ],
    )

    content = response.choices[0].message.content or "{}"
    corrected = json.loads(content).get("corrections", [])
    corrected_by_index = {
        int(item["index"]): item["text"]
        for item in corrected
        if "index" in item and "text" in item
    }

    return [
        SubtitleEntry(
            index=entry.index,
            start=entry.start,
            end=entry.end,
            text=corrected_by_index.get(entry.index, entry.text),
        )
        for entry in entries
    ]


def correct_srt_with_glossary(
    srt_path: Path,
    glossary_path: Path,
    output_path: Path,
    model: str | None = None,
    batch_size: int = 30,
) -> Path:
    entries = parse_srt(srt_path.read_text(encoding="utf-8-sig"))
    glossary = json.loads(glossary_path.read_text(encoding="utf-8"))
    client = get_openai_client()

    corrected_entries: list[SubtitleEntry] = []
    for batch in _chunks(entries, batch_size):
        corrected_entries.extend(correct_entries_with_glossary(batch, glossary, model, client))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(render_srt(corrected_entries), encoding="utf-8")
    return output_path
