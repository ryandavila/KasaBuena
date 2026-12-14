import json

import pytest

from scripts import rescan


def test_rescan_groups_aliases_and_shared_packages(monkeypatch):
    def fake(command, ref):
        if command == "ls":
            return "latest\n1.0\n1.0.0\n1.1\n1.1.2"
        if command == "digest":
            assert ref.rsplit(":", 1)[1] in {"1.1", "latest"}
            return "index"
        assert command == "manifest"
        return json.dumps(
            {
                "manifests": [
                    {"platform": {"os": "linux", "architecture": a}, "digest": a}
                    for a in ["arm64", "amd64"]
                ]
            }
        )

    monkeypatch.setattr(rescan, "crane", fake)
    images = rescan.targets()
    assert images == {
        arch: {f"latest/{arch}", f"1.1/{arch}"} for arch in ["amd64", "arm64"]
    }
    finding = {
        "Severity": "HIGH",
        "VulnerabilityID": "CVE-test",
        "PkgName": "dependency",
        "InstalledVersion": "1",
        "FixedVersion": "2",
    }
    monkeypatch.setattr(
        rescan, "scan", lambda _: {"Results": [{"Vulnerabilities": [finding, finding]}]}
    )
    summary, failed = rescan.report(images)
    assert failed and summary.count("CVE-test") == 1
    assert "1.1/amd64" in summary and "latest/arm64" in summary
    monkeypatch.setattr(rescan, "scan", lambda _: {"Results": [{"Target": "debian"}]})
    assert not rescan.report(images)[1]


def test_incomplete_scan_is_not_clean(monkeypatch):
    monkeypatch.setattr(rescan, "scan", lambda _: {"Results": []})
    with pytest.raises(ValueError, match="No scan targets"):
        rescan.report({"digest": {"latest/amd64"}})


def test_future_minor_and_major_lines_are_scanned(monkeypatch):
    def fake(command, ref):
        if command == "ls":
            return "1.0\n1.1\n1.10\n2.0\nlatest\n2.0.0\nvalidation"
        if command == "digest":
            tag = ref.rsplit(":", 1)[1]
            return "2.0" if tag == "latest" else tag
        assert command == "manifest"
        line = ref.split("@")[1]
        return json.dumps(
            {
                "manifests": [
                    {
                        "platform": {"os": "linux", "architecture": arch},
                        "digest": f"{line}/{arch}",
                    }
                    for arch in ("amd64", "arm64")
                ]
            }
        )

    monkeypatch.setattr(rescan, "crane", fake)
    images = rescan.targets()
    assert set(images) == {
        f"{line}/{arch}"
        for line in ("1.1", "1.10", "2.0")
        for arch in ("amd64", "arm64")
    }
    assert images["2.0/arm64"] == {"2.0/arm64", "latest/arm64"}


@pytest.mark.parametrize("tags", ["1.0\nlatest", "1.0\n1.1\nlatest", "1.1"])
def test_missing_or_unsupported_latest_fails_closed(monkeypatch, tags):
    def fake(command, ref):
        if command == "ls":
            return tags
        assert command == "digest"
        return "retired" if ref.endswith(":latest") else "current"

    monkeypatch.setattr(rescan, "crane", fake)
    with pytest.raises(ValueError, match="latest"):
        rescan.targets()
