"""ConfiguraÃ§Ãµes lidas do arquivo .env."""
import os

from dotenv import load_dotenv

load_dotenv()


def chave_api() -> str:
    return os.getenv("GOOGLE_API_KEY", "")


def modelo() -> str:
    return os.getenv("LLM_MODEL", "")


def timeout() -> float:
    return float(os.getenv("LLM_TIMEOUT", "120"))


def tentativas() -> int:
    return int(os.getenv("LLM_MAX_RETRIES", "3"))
