"""Script stage: topic -> beats JSON, and validation of any script JSON.

Entry points:
  - validate_script(): used by the CLI, the web app and agents.
  - generate_script(): TODO phase 2. Calls the Gemini free-tier API and returns a dict that
    passes validate_script(). Agents (Antigravity) skip this and write the JSON themselves.
"""
from __future__ import annotations

from pathlib import Path

from jsonschema import Draft202012Validator

from .config import FOOTAGE_DIR, SCHEMA_PATH, load_json


def validate_script(script: dict) -> list[str]:
    """Return a list of human-readable problems (empty list means valid)."""
    validator = Draft202012Validator(load_json(SCHEMA_PATH))
    problems = []
    for err in sorted(validator.iter_errors(script), key=lambda e: list(e.path)):
        where = "/".join(str(p) for p in err.path) or "(root)"
        problems.append(f"{where}: {err.message}")
    return problems


def missing_categories(script: dict, footage_dir: Path = FOOTAGE_DIR) -> list[str]:
    """Categories used by beats that have no folder under library/footage."""
    available = {p.name for p in footage_dir.iterdir() if p.is_dir()} if footage_dir.exists() else set()
    used = {b["category"] for b in script.get("beats", []) if "category" in b}
    return sorted(used - available)


def generate_script(topic: str, language: str = "hinglish") -> dict:
    raise NotImplementedError("Phase 2: Gemini free-tier script generation")
