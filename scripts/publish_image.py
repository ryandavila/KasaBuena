"""Publish the tested index and verify GHCR by immutable digest."""

import json
import os
import re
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


def aliases(version: str, tags: set[str]) -> list[str]:
    candidate = tuple(map(int, version.split(".")))
    result = [version.rsplit(".", 1)[0], "latest"]
    for tag in tags:
        if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", tag):
            continue
        current = tuple(map(int, tag.split(".")))
        if current > candidate:
            if current[:2] == candidate[:2]:
                return []
            result = result[:1]
    return result


def publish(version: str, revision: str, digest: str) -> None:
    # One publisher at a time. A failed listing must never mean "empty".
    tags = set(crane("ls", IMAGE).splitlines())
    if version in tags:
        # A rebuild can have a different digest. Recover from the original.
        digest = crane("digest", f"{IMAGE}:{version}")
    else:
        subprocess.run(["docker", "push", f"{IMAGE}:{version}"], check=True)
    verify(version, digest, version, revision)
    for alias in aliases(version, tags):
        if alias in tags:
            previous = json.loads(crane("config", f"{IMAGE}:{alias}"))
            old = previous["config"]["Labels"][LABEL + "version"]
            if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", old):
                raise ValueError(f"Invalid version on {alias}: {old}")
            if tuple(map(int, old.split("."))) > tuple(map(int, version.split("."))):
                raise ValueError(f"Refusing to downgrade {alias} from {old}")
        crane("tag", f"{IMAGE}@{digest}", alias)
        verify(alias, digest, version, revision)


if __name__ == "__main__":
    publish(
        os.environ["GITHUB_REF_NAME"][1:],
        os.environ["GITHUB_SHA"],
        os.environ["DIGEST"],
    )
