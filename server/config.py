"""Tiny .env loader + column mapping (stdlib only)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_env():
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def get(key, default=""):
    return os.environ.get(key, default)


def columns():
    return {
        "id": get("COL_ID", "ID"),
        "type": get("COL_TYPE", "Type"),
        "description": get("COL_DESCRIPTION", "Description"),
        "impact": get("COL_IMPACT", "Impact"),
        "probability": get("COL_PROBABILITY", "Probability"),
        "owner": get("COL_OWNER", "Owner"),
        "due": get("COL_DUE", "Due Date"),
        "mitigation": get("COL_MITIGATION", "Mitigating Action"),
        "milestone": get("COL_MILESTONE", "Milestone Impacted"),
        "release": get("COL_RELEASE", "Release Impacted"),
    }
