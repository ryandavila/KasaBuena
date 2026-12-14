"""Check or synchronize release metadata without creating a tag or publishing."""

import argparse
import json
import re
import subprocess
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPOSE = ROOT / "compose.ghcr.yml"
STABLE = re.compile(r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)")
IMAGE = re.compile(r"(?<=KASABUENA_IMAGE_TAG:-)\d+\.\d+\.\d+(?=\})")


def version() -> str:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    value = project["version"]
    if not STABLE.fullmatch(value):
        raise SystemExit("Expected a stable X.Y.Z project version")
    return value


def check(tag: str | None = None) -> None:
    value = version()
    if tag is not None and tag != f"v{value}":
        raise SystemExit(f"Expected tag v{value}, got {tag}")
    lock = tomllib.loads((ROOT / "uv.lock").read_text())
    if [p["version"] for p in lock["package"] if p["name"] == "kasabuena"] != [value]:
        raise SystemExit("Stale uv.lock. Run just sync-version")
    if IMAGE.findall(COMPOSE.read_text()) != [value]:
        raise SystemExit("Stale Compose image version. Run just sync-version")
    manifest = json.loads((ROOT / ".release-please-manifest.json").read_text())
    if manifest.get(".") != value:
        raise SystemExit("Stale Release Please manifest. Run just sync-version")
    print(f"Release metadata matches v{value}")


def sync(new: str | None) -> None:
    text = COMPOSE.read_text()
    if len(IMAGE.findall(text)) != 1:
        raise SystemExit("Expected exactly one KASABUENA_IMAGE_TAG default")
    if new is not None:
        if not STABLE.fullmatch(new):
            raise SystemExit("Expected a stable X.Y.Z version")
        subprocess.run(["uv", "version", "--no-sync", new], cwd=ROOT, check=True)
    else:
        subprocess.run(["uv", "lock"], cwd=ROOT, check=True)
    value = version()
    COMPOSE.write_text(IMAGE.sub(value, text))
    manifest = ROOT / ".release-please-manifest.json"
    versions = json.loads(manifest.read_text())
    versions["."] = value
    manifest.write_text(json.dumps(versions, indent=2) + "\n")
    check()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--tag", help="also check this Git tag")
    options.add_argument("--sync", action="store_true", help="refresh derived files")
    options.add_argument(
        "--set", metavar="X.Y.Z", help="set the project version and sync"
    )
    args = parser.parse_args()
    if args.sync or args.set is not None:
        sync(args.set)
    else:
        check(args.tag)
