#!/usr/bin/env python3
"""Positive tests: match the rules with rsigma against the simulation logs.

Every rule is evaluated against every log file of its vulnerability. The number of
matches must be exactly the one given in the tests section of info.json, and zero for
log files that are not listed there. The binary is taken from $RSIGMA or the PATH.

Usage: test_logs.py [directory name filter]
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

from common import load, rule_files, vulnerabilities

RSIGMA = os.environ.get("RSIGMA", "rsigma")


def count_matches(rule_path, rules, log):
    """Return the number of matches of one rule. Correlations are evaluated with their base rules."""
    rule = rules[rule_path]
    needed = [rule_path]
    for reference in (rule.get("correlation") or {}).get("rules", []):
        needed += [p for p, r in rules.items() if reference in (r.get("id"), r.get("name"))]
    with tempfile.TemporaryDirectory() as tmp:
        for path in needed:
            shutil.copy(path, tmp)
        with open(log, encoding="utf-8") as events:
            result = subprocess.run(
                [RSIGMA, "engine", "eval", "-r", tmp, "--quiet", "--no-stats", "--output-format", "ndjson"],
                stdin=events, capture_output=True, encoding="utf-8",
            )
    if result.stderr.strip() or result.returncode not in (0, 1):
        raise RuntimeError(result.stderr.strip() or f"rsigma exit code {result.returncode}")
    matches = [json.loads(line) for line in result.stdout.split("\n") if line]
    return sum(match.get("rule_id") == rule["id"] for match in matches)


failed = total = 0
selection = sys.argv[1] if len(sys.argv) > 1 else ""
for directory in vulnerabilities():
    if selection not in directory.name:
        continue
    rules = {path: load(path) for path in rule_files(directory)}
    tests = load(directory / "info.json")["tests"]
    logs = sorted((directory / "logs").glob("*.jsonl"))
    problems = [f"unknown rule {name}" for name in tests if directory / name not in rules]
    for path in rules:
        expected = tests.get(path.name) or {}
        problems += [f"{path.name}: unknown log {name}" for name in expected if directory / "logs" / name not in logs]
        if not any(expected.values()):
            problems.append(f"{path.name}: no positive test")
        for log in logs:
            total += 1
            want = expected.get(log.name, 0)
            try:
                got = count_matches(path, rules, log)
            except RuntimeError as e:
                problems.append(f"{path.name} / {log.name}: {e}")
                continue
            if got != want:
                problems.append(f"{path.name} / {log.name}: expected {want} matches, got {got}")
    print("FAIL" if problems else "OK  ", directory.name)
    for problem in problems:
        print("      ", problem)
    failed += len(problems)
print(f"{total} rule and log combinations tested, {failed} problems.")
sys.exit(bool(failed or not total))
