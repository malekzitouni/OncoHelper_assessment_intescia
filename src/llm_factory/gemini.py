import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


class GoogleGen:
    def __init__(self, model: str | None = None):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY is not configured. Copy .env.example to .env and add a valid key."
            )

        self.llm = ChatGoogleGenerativeAI(
            model=model or os.getenv("GEMINI_MODEL", "gemini-2.0-flash"),
            temperature=0.2,
            max_output_tokens=1500,
            google_api_key=api_key,
        )

    def __call__(self, messages):
        return self.llm.invoke(messages)
