"""Rescan supported release lines once per platform digest, without issue spam."""

import json
import os
import re
import subprocess
from collections import defaultdict
from pathlib import Path

from scripts.publish_image import IMAGE, crane

# Advance this floor when another minor line reaches end of life.
MIN_SUPPORTED_LINE = (1, 1)


def targets() -> dict[str, set[str]]:
    tags = set(crane("ls", IMAGE).splitlines())
    if "latest" not in tags:
        raise ValueError("Missing latest tag")
    indexes = defaultdict(set)
    for tag in sorted(tags):
        if not re.fullmatch(r"[0-9]+\.[0-9]+", tag):
            continue
        if tuple(map(int, tag.split("."))) >= MIN_SUPPORTED_LINE:
            indexes[crane("digest", f"{IMAGE}:{tag}")].add(tag)

    latest = crane("digest", f"{IMAGE}:latest")
    if latest not in indexes:
        raise ValueError("latest does not match a supported release line")
    indexes[latest].add("latest")
    images = defaultdict(set)
    for digest, names in indexes.items():
        index = json.loads(crane("manifest", f"{IMAGE}@{digest}"))
        for arch in ("amd64", "arm64"):
            (platform,) = [
                item["digest"]
                for item in index["manifests"]
                if item.get("platform", {}).get("os") == "linux"
                and item["platform"]["architecture"] == arch
            ]
            images[platform].update(f"{tag}/{arch}" for tag in names)
    return dict(images)


def scan(digest: str) -> dict:
    return json.loads(
        subprocess.check_output(
            [
                "trivy",
                "image",
                "--image-src",
                "remote",
                "--scanners",
                "vuln",
                "--severity",
                "HIGH,CRITICAL",
                "--ignore-unfixed",
                "--no-progress",
                "--format",
                "json",
                f"{IMAGE}@{digest}",
            ]
        )
    )


def report(images: dict[str, set[str]]) -> tuple[str, bool]:
    rows = defaultdict(set)
    lines = ["### Published image rescan", ""]
    for digest, labels in sorted(images.items()):
        lines.append(f"- {', '.join(sorted(labels))} `{digest}`")
        results = scan(digest)["Results"]
        if not results:
            raise ValueError(f"No scan targets found for {digest}")
        for result in results:
            for finding in result.get("Vulnerabilities", []):
                key = tuple(
                    finding[k]
                    for k in (
                        "Severity",
                        "VulnerabilityID",
                        "PkgName",
                        "InstalledVersion",
                        "FixedVersion",
                    )
                )
                rows[key].update(labels)
    lines.extend(["", f"Fixable high or critical findings: {len(rows)}", ""])
    for (severity, vuln, package, installed, fixed), labels in sorted(rows.items()):
        lines.append(
            f"- {severity} {vuln} — `{package}` {installed} → {fixed} ({', '.join(sorted(labels))})"
        )
    return "\n".join(lines) + "\n", bool(rows)


if __name__ == "__main__":
    summary, failed = report(targets())
    print(summary)
    if path := os.getenv("GITHUB_STEP_SUMMARY"):
        Path(path).write_text(summary)
    raise SystemExit(int(failed))
