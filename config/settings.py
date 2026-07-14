import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = os.getenv("DEBUG", "true").lower() == "true"

SECRET_KEY = os.getenv("SECRET_KEY", "datafinderagentos-token-secret-key-change-in-production")

PORT = int(os.getenv("PORT", 10010))

DATABASE_PATH = BASE_DIR / "database" / "finderos.db"

TEMPLATE_PATH = BASE_DIR / "app" / "templates"
STATIC_PATH = BASE_DIR / "app" / "static"

LOGIN_URL = "/"
ADMIN_LOGIN_URL = "/admin"

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")

SESSION_COOKIE_NAME = "datafinder_session"
SESSION_EXPIRES_DAYS = 7

MAX_CONTENT_LENGTH = 50 * 1024 * 1024

ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")

PASSWORD_HASH_ALGORITHM = "sha256"
PASSWORD_HASH_ITERATIONS = 100000
PASSWORD_SALT_LENGTH = 16

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = BASE_DIR / "logs" / "app.log"