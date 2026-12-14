"""Single-process JSON restore. No await between staging and commit.

Persist the original documents before replacing any file. A leftover journal
means the transaction didn't commit, including when the process was killed.
Only configured store paths are eligible for recovery.
"""

import json
from pathlib import Path

from .fsutil import atomic_write_text


def _read(path: Path) -> str | None:
    try:
        return path.read_text()
    except FileNotFoundError:
        return None


def recover(journal: Path, paths: dict[str, Path]) -> bool:
    text = _read(journal)
    if text is None:
        return False
    originals = json.loads(text)
    if (
        not isinstance(originals, dict)
        or not originals
        or any(
            key not in paths or (value is not None and not isinstance(value, str))
            for key, value in originals.items()
        )
    ):
        raise ValueError("Invalid restore journal")
    for key, original in originals.items():
        path = paths[key]
        if original is None:
            path.unlink(missing_ok=True)
        elif _read(path) != original:
            atomic_write_text(path, original)
    journal.unlink()
    return True


def commit(journal: Path, paths: dict[str, Path], documents: dict[str, object]) -> None:
    if journal.exists():
        raise OSError("Unfinished restore requires recovery")
    targets = {p.resolve() for p in [journal, *paths.values()]}
    if len(targets) != len(paths) + 1:
        raise OSError("Overlapping restore paths")
    staged = {
        key: json.dumps(data, indent=2, allow_nan=False)
        for key, data in documents.items()
    }
    originals = {key: _read(paths[key]) for key in staged}
    atomic_write_text(journal, json.dumps(originals))
    try:
        for key, text in staged.items():
            atomic_write_text(paths[key], text)
        journal.unlink()
    except OSError:
        recover(journal, paths)
        raise
