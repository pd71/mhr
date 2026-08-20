import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_PATH = os.getenv("DATABASE_PATH", str(BASE_DIR / "claims.db"))
API_TOKEN = os.getenv("API_TOKEN", "")
APP_HOST = os.getenv("APP_HOST", "0.0.0.0")
APP_PORT = int(os.getenv("APP_PORT", "8000"))
YOXA_TRIGGER_URL = os.getenv(
    "YOXA_TRIGGER_URL",
    "https://yoxa.ai/api/v1/public/workflow-deployments/de17ed08-72c9-4a24-a6ef-8dae3c21e41e/trigger",
)
YOXA_SECRET = os.getenv(
    "YOXA_SECRET",
    "yoxa_dep_K8v39mWOC3vtZEVZ5C94Yik0DnjMcXQF5A3Z9LFz9mw",
)

