"""Publish the tested index and verify GHCR by immutable digest."""

import json
import os
import subprocess

IMAGE = "ghcr.io/ryandavila/kasabuena"
LABEL = "org.opencontainers.image."


def crane(*args: str) -> str:
    return subprocess.check_output(["crane", *args], text=True).strip()


def verify(tag: str, digest: str, version: str, revision: str) -> None:
    actual = crane("digest", f"{IMAGE}:{tag}")
    if actual != digest:
        raise ValueError(f"{tag}: expected {digest}, got {actual}")
    index = json.loads(crane("manifest", f"{IMAGE}@{digest}"))
    for arch in ("amd64", "arm64"):
        matches = [
            item["digest"]
            for item in index["manifests"]
            if item.get("platform", {}).get("os") == "linux"
            and item["platform"]["architecture"] == arch
        ]
        if len(matches) != 1:
            raise ValueError(f"{tag}: expected one linux/{arch} manifest")
        config = json.loads(crane("config", f"{IMAGE}@{matches[0]}"))
        labels = config["config"]["Labels"]
        if (
            config["os"] != "linux"
            or config["architecture"] != arch
            or labels[LABEL + "version"] != version
            or labels[LABEL + "revision"] != revision
        ):
            raise ValueError(f"{tag}: incorrect linux/{arch} metadata")
        print(f"Verified {tag} linux/{arch} {matches[0]}")


if __name__ == "__main__":
    for ref in os.environ["TAGS"].splitlines():
        subprocess.run(["docker", "push", ref], check=True)
        verify(
            ref.split(":")[-1],
            os.environ["DIGEST"],
            os.environ["GITHUB_REF_NAME"][1:],
            os.environ["GITHUB_SHA"],
        )
