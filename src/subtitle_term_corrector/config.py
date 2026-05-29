import os

from dotenv import load_dotenv
from openai import OpenAI


def get_openai_client() -> OpenAI:
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is required for AI terminology extraction and correction.")
    return OpenAI(api_key=api_key)


def get_default_model() -> str:
    load_dotenv()
    return os.getenv("OPENAI_MODEL", "gpt-4o-mini")
