"""Server-side configuration for SKYTRACE AI."""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Application settings loaded securely from environment variables."""

    SECRET_KEY = os.getenv("SECRET_KEY", "skytrace-dev-secret-change-in-prod")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    PORT = int(os.getenv("PORT", "8080"))
    HOST = os.getenv("HOST", "0.0.0.0")
    MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "32"))
    MAX_CONTENT_LENGTH = MAX_UPLOAD_MB * 1024 * 1024

    DATA_DIR = BASE_DIR / "data"
    UPLOAD_DIR = DATA_DIR / "uploads"
    ANALYSES_FILE = DATA_DIR / "analyses.json"

    @classmethod
    def ensure_dirs(cls) -> None:
        cls.DATA_DIR.mkdir(parents=True, exist_ok=True)
        cls.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    @classmethod
    def gemini_configured(cls) -> bool:
        return bool(cls.GEMINI_API_KEY and len(cls.GEMINI_API_KEY) > 10)
