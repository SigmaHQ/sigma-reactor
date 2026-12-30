#!/usr/bin/env python3
"""Check the repository conventions that sigma check does not cover."""
import json
import re
import sys

from common import ROOT, load, rule_files, vulnerabilities

errors = []
ids = {}


def error(path, message):
    errors.append(f"{path.relative_to(ROOT)}: {message}")


for directory in vulnerabilities():
    year, month = directory.parts[-3:-1]
    if not (re.fullmatch(r"\d{4}", year) and re.fullmatch(r"\d{2}", month)):
        error(directory, "path must be rules/<year>/<month>/<vulnerability>")

    info_path = directory / "info.json"
    if not info_path.is_file():
        error(directory, "info.json is missing")
        continue
    info = load(info_path)
    for field in ("name", "date_added", "product", "sources", "tests"):
        if not info.get(field):
            error(info_path, f"field '{field}' is missing or empty")
    if str(info.get("date_added"))[:7] != f"{year}-{month}":
        error(info_path, "date_added does not match the year and month of the directory")

    rating = directory / "AI-Generation-Rating.md"
    if not rating.is_file():
        error(directory, "AI-Generation-Rating.md is missing")
    rating_text = rating.read_text(encoding="utf-8") if rating.is_file() else ""

    rules = rule_files(directory)
    if not rules:
        error(directory, "contains no Sigma rule")
    for path in rules:
        rule = load(path)
        if rule.get("status") != "experimental":
            error(path, "status must be experimental")
        if "(AI assisted)" not in rule.get("author", ""):
            error(path, "author must contain '(AI assisted)'")
        if rule.get("id") in ids:
            error(path, f"rule id is already used by {ids[rule['id']]}")
        ids[rule.get("id")] = path.name
        if rating_text and path.name not in rating_text:
            error(rating, f"has no rating for {path.name}")

    logs = sorted((directory / "logs").glob("*"))
    if not logs:
        error(directory, "logs directory is missing or empty")
    for path in logs:
        if path.suffix != ".jsonl":
            error(path, "logs must be in JSONL format")
            continue
        with open(path, encoding="utf-8", newline="\n") as f:
            for number, line in enumerate(f, 1):
                try:
                    if not isinstance(json.loads(line), dict):
                        raise ValueError("not a JSON object")
                except ValueError as e:
                    error(path, f"line {number}: {e}")
                    break

no_rules_path = ROOT / "no-rules.json"
covered = {cve for directory in vulnerabilities() for cve in re.findall(r"CVE-\d{4}-\d+", directory.name)}
seen = set()
for entry in load(no_rules_path):
    name = entry.get("name")
    for field in ("name", "date_validated", "product", "sources", "reason"):
        if not entry.get(field):
            error(no_rules_path, f"{name}: field '{field}' is missing or empty")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(entry.get("date_validated"))):
        error(no_rules_path, f"{name}: date_validated must be YYYY-MM-DD")
    if name in covered:
        error(no_rules_path, f"{name}: has rules, remove the entry")
    if name in seen:
        error(no_rules_path, f"{name}: duplicate entry")
    seen.add(name)

print("\n".join(errors) or f"{len(ids)} rules in {len(vulnerabilities())} directories checked, no errors.")
sys.exit(bool(errors))
