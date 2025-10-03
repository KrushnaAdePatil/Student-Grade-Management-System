"""Application configuration for the Student Grade Management System."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)


class Config:
    """Default configuration settings."""

    SECRET_KEY = os.environ.get("SGMS_SECRET_KEY", "sgms-dev-secret-change-in-production")
    DATABASE_PATH = os.environ.get("SGMS_DB_PATH", str(DATA_DIR / "sgms.db"))
    INSTITUTION_NAME = os.environ.get("SGMS_INSTITUTION", "Horizon Academy of Science & Technology")
    INSTITUTION_SUBTITLE = "Academic Affairs & Examination Cell"
    ACADEMIC_YEAR = "2026-2027"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # Default admin account created on first initialization
    DEFAULT_ADMIN_USERNAME = os.environ.get("SGMS_ADMIN_USER", "admin")
    DEFAULT_ADMIN_PASSWORD = os.environ.get("SGMS_ADMIN_PASS", "admin123")
    DEFAULT_ADMIN_NAME = "Dr. Sarah Mitchell (Academic Admin)"


class TestConfig(Config):
    """Configuration used during automated testing."""

    TESTING = True
    DATABASE_PATH = ":memory:"
