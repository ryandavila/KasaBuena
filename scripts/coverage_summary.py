"""Summarize line counts without exposing source or test data in PR summaries."""

import json
from pathlib import Path

api = json.loads(Path("build/python-coverage.json").read_text())["totals"]
web = json.loads(Path("web/build/coverage/coverage-summary.json").read_text())
print("### Unit test line coverage\n")
print("| Suite | Covered | Total | Coverage |")
print("| --- | ---: | ---: | ---: |")
for suite, covered, total in (
    ("pytest (api)", api["covered_lines"], api["num_statements"]),
    ("Vitest (src)", web["total"]["lines"]["covered"], web["total"]["lines"]["total"]),
):
    print(f"| {suite} | {covered} | {total} | {covered / total:.2%} |")
