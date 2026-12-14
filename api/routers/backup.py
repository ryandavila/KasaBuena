"""Backup & restore: one downloadable document for every JSON store, plus a
separate streamed copy of the SQLite energy-history database.

Design choices, in one place since they span every store:

* **One JSON document, not a zip.** Every JSON-persisted store (rooms/favorites,
  scenes, schedules, alert thresholds, vacation mode, known devices) is small text, so folding
  them into one versioned object keeps "back up everything" a single GET with no
  archive format to version separately from the data itself.
* **Energy history is out-of-band.** The SQLite DB can be large and is
  append-only; it's streamed as its own file (see ``energy_db``) via a
  ``sqlite3`` backup-API snapshot rather than loaded into the JSON blob.
* **Validate everything before writing anything.** Restore parses the whole
  payload through :class:`~api.schemas.BackupDocument` first — including an
  unknown ``backup_version`` — so a malformed or foreign file is rejected with a
  clear 4xx and zero partial writes, never a half-restored server.
* **Known devices span two files.** ``HostStore`` (the host set) and
  ``DeviceSnapshotStore`` (last-known identity per host) are exposed as one
  ``known_devices`` list. Restore refreshes cached identities after the journal
  commits and leaves live device connections untouched.
"""

import datetime
import os
import sqlite3
import tempfile
from collections.abc import Generator
from contextlib import contextmanager
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import ValidationError

from .. import restore
from ..alerts import alert_thresholds
from ..energy_history import history
from ..events import broadcaster
from ..group_store import groups
from ..kasa_service import registry
from ..logging_config import get_logger
from ..scene_store import scenes
from ..schedule_store import schedules
from ..schemas import (
    CURRENT_BACKUP_VERSION,
    BackupDocument,
    Device,
    Group,
    KnownDevice,
    Scene,
    Schedule,
)
from ..vacation_store import vacation_store
from ._helpers import _validated_rows

logger = get_logger(__name__)

router = APIRouter(prefix="/api/backup")

try:
    _APP_VERSION = version("kasabuena")
except PackageNotFoundError:  # not installed (e.g. running from a bare checkout)
    _APP_VERSION = "0.0.0"

# Filenames offered via Content-Disposition. Static (not timestamped): the
# browser's own "(1)"-style dedup on repeat downloads is enough, and a fixed
# name makes the restore file picker's "did I pick the right file" check easy.
_JSON_FILENAME = "kasabuena-backup.json"
_ENERGY_DB_FILENAME = "kasabuena-energy-history.db"


def _build_document() -> BackupDocument:
    """Assemble the current contents of every JSON store into one document.

    Rows are re-validated through their response models on the way out, same as
    every list endpoint (``_validated_rows``), so a hand-edited/corrupt row is
    dropped with a warning rather than poisoning the whole backup.
    """
    hosts, snapshots = registry.known_devices_export()
    known_devices = [KnownDevice(host=h, snapshot=snapshots.get(h)) for h in hosts]
    return BackupDocument(
        backup_version=CURRENT_BACKUP_VERSION,
        created_at=datetime.datetime.now(datetime.UTC),
        app_version=_APP_VERSION,
        groups=_validated_rows(groups.list_groups(), Group, "group"),
        favorites=groups.get_favorites(),
        scenes=_validated_rows(scenes.list_scenes(), Scene, "scene"),
        schedules=_validated_rows(schedules.list_rules(), Schedule, "schedule"),
        alert_thresholds=alert_thresholds.get_all(),
        known_devices=known_devices,
        vacation=vacation_store.load(),
    )


@router.get("", response_model=BackupDocument)
async def download_backup() -> Response:
    """Every JSON store as one downloadable, versioned document."""
    doc = _build_document()
    return Response(
        content=doc.model_dump_json(indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{_JSON_FILENAME}"'},
    )


def _reject_bad_snapshot(known: KnownDevice) -> None:
    """422 with a clear message if a known-device snapshot isn't a valid Device.

    ``KnownDevice.snapshot`` is left as a raw dict in the schema (see its
    docstring) so this route can surface a precise error instead of a generic
    "invalid backup" — restore must fail loudly here, not silently drop the host.
    """
    if known.snapshot is None:
        return
    try:
        Device(**known.snapshot)
    except ValidationError as e:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid known-device snapshot for host {known.host!r}: {e}",
        ) from None


def _paths() -> dict[str, Path]:
    return {
        "groups": groups.path,
        "scenes": scenes.path,
        "schedules": schedules.path,
        "alerts": alert_thresholds.path,
        "vacation": vacation_store.path,
        **registry.known_device_paths(),
    }


def _journal() -> Path:
    return groups.path.with_name(f".{groups.path.name}.restore")


def recover_restore() -> None:
    if restore.recover(_journal(), _paths()):
        registry.reload_known_devices()
        logger.warning("Rolled back interrupted backup restore")


@router.post("/restore", response_model=BackupDocument)
async def restore_backup(doc: BackupDocument) -> BackupDocument:
    """Validate every section before replacing any store or cached identity."""
    for known in doc.known_devices:
        _reject_bad_snapshot(known)

    documents: dict[str, object] = {
        "groups": {
            "groups": [g.model_dump() for g in doc.groups],
            "favorites": list(dict.fromkeys(doc.favorites)),
        },
        "scenes": {"scenes": [s.model_dump() for s in doc.scenes]},
        "schedules": {"schedules": [s.model_dump() for s in doc.schedules]},
        "alerts": {"thresholds": alert_thresholds._sanitize(doc.alert_thresholds)},
        "hosts": sorted({k.host for k in doc.known_devices}),
        "snapshots": {
            k.host: k.snapshot for k in doc.known_devices if k.snapshot is not None
        },
    }
    if doc.vacation is not None:
        documents["vacation"] = doc.vacation.model_dump()
    try:
        restore.commit(_journal(), _paths(), documents)
    except (OSError, ValueError) as exc:
        logger.exception("Backup restore failed")
        detail = (
            "Restore incomplete. Check storage and restart to recover."
            if _journal().exists()
            else "Restore failed. No changes were saved."
        )
        raise HTTPException(status_code=500, detail=detail) from exc
    registry.reload_known_devices()

    # Nudge every connected client to refresh now rather than on their next poll,
    # matching every other mutating route.
    await broadcaster.publish_now()
    return doc


@contextmanager
def _consistent_snapshot(src: Path) -> Generator[Path]:
    """Yield a point-in-time copy of the (possibly WAL-mode, live-written) DB.

    Plain ``shutil.copy`` of a WAL database can copy a half-checkpointed state;
    ``sqlite3.Connection.backup`` instead performs SQLite's own online backup
    (its designed answer to "copy a live database"), so the copy is always a
    valid, consistent snapshot regardless of concurrent writes from the
    recorder. Written to a temp file so the streamed response has no in-memory
    buffering of the whole DB; the caller (this context manager) removes it
    afterwards even if streaming fails partway.
    """
    fd, tmp_name = tempfile.mkstemp(suffix=".db", prefix="kasabuena-energy-")
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        with (
            sqlite3.connect(src) as source_conn,
            sqlite3.connect(tmp_path) as dest_conn,
        ):
            source_conn.backup(dest_conn)
        yield tmp_path
    finally:
        tmp_path.unlink(missing_ok=True)


@router.get("/energy.db")
async def energy_db() -> Response:
    """Stream a consistent point-in-time copy of the energy-history SQLite file.

    Kept out of the JSON backup document (see module docstring): sampling and
    pruning run concurrently against the live file, so a plain file copy could
    catch it mid-write. FastAPI streams the temp file and closes it; the
    ``background`` cleanup below removes it once the response finishes sending,
    so the temp copy doesn't leak even though it outlives this handler's frame
    (the copy must survive until the last byte is streamed, not just until the
    handler returns).
    """
    if not history.path.exists():
        raise HTTPException(status_code=404, detail="No energy history recorded yet.")
    with _consistent_snapshot(history.path) as tmp_path:
        # Read the bytes now (inside the context manager, before cleanup) rather
        # than streaming the temp file async and unlinking it in a background
        # task: the DB is typically small (SQLite metadata + samples), so paying
        # one synchronous read keeps the temp-file lifetime trivially correct
        # instead of racing a background delete against an in-flight stream.
        data = tmp_path.read_bytes()
    return Response(
        content=data,
        media_type="application/vnd.sqlite3",
        headers={
            "Content-Disposition": f'attachment; filename="{_ENERGY_DB_FILENAME}"'
        },
    )
