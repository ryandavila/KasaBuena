import json

import pytest

from scripts import rescan


def test_rescan_groups_aliases_and_shared_packages(monkeypatch):
    def fake(command, ref):
        if command == "ls":
            return "latest\n1.1\n1.1.1"
        if command == "digest":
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
