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
