from unittest.mock import Mock

import pytest

from scripts import release_version as release


@pytest.fixture
def metadata(tmp_path, monkeypatch):
    compose = tmp_path / "compose.ghcr.yml"
    monkeypatch.setattr(release, "ROOT", tmp_path)
    monkeypatch.setattr(release, "COMPOSE", compose)
    (tmp_path / "pyproject.toml").write_text('[project]\nversion = "1.2.3"')
    (tmp_path / "uv.lock").write_text(
        '[[package]]\nname = "kasabuena"\nversion = "1.2.3"'
    )
    compose.write_text("image: app:${KASABUENA_IMAGE_TAG:-1.2.3}\n")
    (tmp_path / ".release-please-manifest.json").write_text('{".": "1.2.3"}')
    return tmp_path


def test_release_requires_matching_stable_tag(metadata):
    release.check("v1.2.3")
    with pytest.raises(SystemExit, match="Expected tag"):
        release.check("v1.2.4")
    with pytest.raises(SystemExit, match="stable"):
        release.sync("1.2.3-rc1")


def test_release_rejects_stale_lock(metadata):
    (metadata / "uv.lock").write_text(
        '[[package]]\nname = "kasabuena"\nversion = "1.2.2"'
    )
    with pytest.raises(SystemExit, match="Stale uv.lock"):
        release.check()


def test_sync_updates_only_the_image_default(metadata, monkeypatch):
    run = Mock()
    monkeypatch.setattr(release.subprocess, "run", run)
    release.COMPOSE.write_text("# 1.2.2\nimage: app:${KASABUENA_IMAGE_TAG:-1.2.2}\n")
    with pytest.raises(SystemExit, match="Stale Compose"):
        release.check()
    release.sync(None)
    run.assert_called_once_with(["uv", "lock"], cwd=metadata, check=True)
    assert (
        release.COMPOSE.read_text()
        == "# 1.2.2\nimage: app:${KASABUENA_IMAGE_TAG:-1.2.3}\n"
    )


def test_manifest_must_follow_the_project_version(metadata, monkeypatch):
    monkeypatch.setattr(release.subprocess, "run", Mock())
    (metadata / ".release-please-manifest.json").write_text('{".": "1.2.2"}')
    with pytest.raises(SystemExit, match="Stale Release Please manifest"):
        release.check()
    release.sync(None)
    release.check("v1.2.3")
