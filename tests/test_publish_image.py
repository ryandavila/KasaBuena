import json
import subprocess

import pytest

from scripts import publish_image as registry


@pytest.mark.parametrize(
    "fault", ["", "missing", "digest", "platform", "revision", "version"]
)
def test_verify(monkeypatch, fault):
    def fake(command, ref):
        if fault == "missing":
            raise subprocess.CalledProcessError(1, command)
        if command == "digest":
            return "wrong" if fault == "digest" else "index"
        if command == "manifest":
            return json.dumps(
                {
                    "manifests": [
                        {
                            "digest": arch,
                            "platform": {"os": "linux", "architecture": arch},
                        }
                        for arch in ("amd64", "arm64")
                        if fault != "platform" or arch != "arm64"
                    ]
                }
            )
        labels = {
            registry.LABEL + "version": "1.0.0",
            registry.LABEL + "revision": "abc",
        }
        if fault:
            labels[registry.LABEL + fault] = "bad"
        return json.dumps(
            {
                "os": "linux",
                "architecture": ref.split("@")[1],
                "config": {"Labels": labels},
            }
        )

    monkeypatch.setattr(registry, "crane", fake)
    if fault:
        with pytest.raises((ValueError, subprocess.CalledProcessError)):
            registry.verify("latest", "index", "1.0.0", "abc")
    else:
        registry.verify("latest", "index", "1.0.0", "abc")


@pytest.mark.parametrize(
    ("version", "expected"),
    [
        ("1.10.0", ["1.10", "latest"]),
        ("1.9.10", ["1.9"]),
        ("1.9.8", []),
        ("1.9.9", ["1.9"]),
        ("2.0.0", ["2.0", "latest"]),
    ],
)
def test_aliases(version, expected):
    assert (
        registry.aliases(
            version, {"1.9.9", "1.9.1", "1.9", "latest", "1.10.0-rc", "1.10.0"}
        )
        == expected
    )


def test_recover_existing_index(monkeypatch):
    calls = []

    def fake(command, *args):
        calls.append((command, *args))
        return {"ls": "1.2.0", "digest": "original", "tag": ""}[command]

    monkeypatch.setattr(registry, "crane", fake)
    monkeypatch.setattr(registry, "verify", lambda *args: calls.append(args))
    monkeypatch.setattr(
        subprocess, "run", lambda *args, **kwargs: pytest.fail("overwrote exact tag")
    )
    digest, tags, _ = registry.publish("1.2.0", "abc", "rebuild")
    assert digest == "original"
    assert tags == ["1.2.0", "1.2", "latest"]
    assert ("tag", registry.IMAGE + "@original", "latest") in calls
    assert ("1.2", "original", "1.2.0", "abc") in calls


def test_failed_listing_never_pushes(monkeypatch):
    def unavailable(command, ref):
        assert command == "ls"
        raise subprocess.CalledProcessError(1, command)

    monkeypatch.setattr(registry, "crane", unavailable)
    monkeypatch.setattr(
        subprocess, "run", lambda *args, **kwargs: pytest.fail("unexpected push")
    )
    with pytest.raises(subprocess.CalledProcessError):
        registry.publish("1.2.3", "abc", "index")


def test_newer_alias_survives_missing_exact_tag(monkeypatch):
    def fake(command, ref):
        if command == "ls":
            return "1.2.3\n1.2\nlatest"
        if command == "digest":
            return "original"
        assert command == "config"
        return json.dumps(
            {"config": {"Labels": {registry.LABEL + "version": "1.2.10"}}}
        )

    monkeypatch.setattr(registry, "crane", fake)
    monkeypatch.setattr(registry, "verify", lambda *args: None)
    with pytest.raises(ValueError, match="Refusing to downgrade"):
        registry.publish("1.2.3", "abc", "rebuild")


def test_failed_exact_check_prevents_alias_writes(monkeypatch):
    pushed = []

    def fake(command, ref):
        if command == "ls":
            return "1.2.2"
        assert command == "digest"
        return "unexpected"

    def record(args, *, check):
        assert check
        pushed.append(args)

    monkeypatch.setattr(registry, "crane", fake)
    monkeypatch.setattr(subprocess, "run", record)
    with pytest.raises(ValueError, match="expected candidate"):
        registry.publish("1.2.3", "abc", "candidate")
    assert pushed == [["docker", "push", registry.IMAGE + ":1.2.3"]]
