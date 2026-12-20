from datetime import datetime
from pathlib import Path
import os
from dotenv import load_dotenv
from urllib.parse import quote

dotenv_path = os.path.join(os.path.dirname(__file__), ".env")
load_dotenv(dotenv_path)
year = datetime.now().year

VERSION_FILE = Path(__file__).resolve().parent.parent / "VERSION"


def read_version() -> str:
    """Read the version from the repo-tracked VERSION file."""
    return VERSION_FILE.read_text(encoding="utf-8").strip()


class Settings:
    SITE_TITLE = os.getenv("SITE_TITLE")
    VERSION = read_version()
    SECRET_KEY = os.getenv("SECRET_KEY")
    ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES"))
    YEAR = year
    POSTGRES_SERVER = os.getenv("POSTGRES_SERVER")
    POSTGRES_USER = os.getenv("POSTGRES_USER")
    POSTGRES_PASSWORD = quote(os.getenv("POSTGRES_PASSWORD"))
    POSTGRES_DB = os.getenv("POSTGRES_DB")
    POSTGRES_PORT = os.getenv("POSTGRES_PORT")
    MAILGUN_KEY = os.getenv("MAILGUN_KEY")
    MAILGUN_URL = os.getenv("MAILGUN_URL")
    POSTMASTER_EMAIL = os.getenv("POSTMASTER_EMAIL")
    TURNSTILE_SITEKEY = os.getenv("TURNSTILE_SITEKEY")
    TURNSTILE_SECRET = os.getenv("TURNSTILE_SECRET")

    def quote_response(self, request, quote, user_email: str = None) -> dict:
        return {
            "request": request,
            "site_title": self.SITE_TITLE,
            "year": self.YEAR,
            "version": self.VERSION,
            "page_title": "Daily Quote!",
            "daily_quote": quote,
            "email": user_email
        }

    def non_quote_response(self, request, user_email: str = None) -> dict:
        return {
            "request": request,
            "site_title": self.SITE_TITLE,
            "year": self.YEAR,
            "version": self.VERSION,
            "email": user_email
        }


settings = Settings()
