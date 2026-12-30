"""Shared helpers for the repository tests."""
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
RULES = ROOT / "rules"


def vulnerabilities():
    """Return all vulnerability directories (rules/<year>/<month>/<vulnerability>)."""
    return sorted(p for p in RULES.glob("*/*/*") if p.is_dir())


def rule_files(directory):
    return sorted(directory.glob("*.yml"))


def load(path):
    """Load a rule (YAML) or an info.json."""
    with open(path, encoding="utf-8") as f:
        return json.load(f) if path.suffix == ".json" else yaml.safe_load(f)
