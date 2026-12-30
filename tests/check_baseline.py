#!/usr/bin/env python3
"""Negative tests: fail if evtx-sigma-checker reported matches in a baseline.

Usage: check_baseline.py <findings.json>
Known false positives are listed in known-FPs.csv (RuleId;RuleName;MatchString), where
MatchString is a regular expression that is searched in the finding.
"""
import collections
import csv
import json
import re
import sys

from common import ROOT

with open(ROOT / "tests" / "known-FPs.csv", encoding="utf-8", newline="") as f:
    known = [(row["RuleId"], re.compile(row["MatchString"], re.I)) for row in csv.DictReader(f, delimiter=";")]
with open(sys.argv[1], encoding="utf-8", errors="replace") as f:
    findings = [(json.loads(line), line) for line in f if line.strip()]

new = [
    (finding, line) for finding, line in findings
    if not any(finding["RuleId"] == rule_id and pattern.search(line) for rule_id, pattern in known)
]
for _, line in new[:50]:
    print(line.strip())
for title, number in collections.Counter(finding["RuleTitle"] for finding, _ in new).most_common():
    print(f"{number:6} {title}")
print(f"{len(findings)} matches in the baseline, {len(findings) - len(new)} of them known false positives.")
sys.exit(bool(new))
