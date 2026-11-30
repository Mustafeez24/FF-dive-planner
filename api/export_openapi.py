"""Writes the API's OpenAPI schema to frontend/openapi.json, which the frontend generates its TypeScript types from."""

import json
from pathlib import Path

from api.config import ROOT
from api.main import create_app

TARGET = ROOT / "frontend" / "openapi.json"


def schema() -> dict:
    return create_app().openapi()


if __name__ == "__main__":
    TARGET.write_text(json.dumps(schema(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {TARGET.relative_to(ROOT)}")
