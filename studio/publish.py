"""Protect the fixed Power BI paths against a failed refresh on a local filesystem."""

import filecmp
import shutil
from pathlib import Path


def ensure_idle(root):
    if (Path(root) / "data/.publishing").exists():
        raise RuntimeError(
            "Refresh in progress or interrupted. See docs/ARCHITECTURE.md before retrying."
        )


def publish(stage, data):
    """Move old targets aside first. Retain backups on any unrecoverable rollback."""
    journal = data / ".publishing"
    try:
        journal.mkdir()
    except FileExistsError as exc:
        raise RuntimeError(
            f"Refresh already active or interrupted. Inspect {journal} first."
        ) from exc
    backups = []
    new_files = []
    dest = journal
    try:
        pending = []
        filecmp.clear_cache()
        for fresh in [*sorted(stage.rglob("*.parquet")), stage / "run.json"]:
            relative = fresh.relative_to(stage)
            dest = data / relative
            if dest.exists() and filecmp.cmp(fresh, dest, shallow=False):
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            pending.append((fresh, dest))
            if dest.exists():
                backup = journal / relative
                backup.parent.mkdir(parents=True, exist_ok=True)
                dest.replace(backup)
                backups.append((backup, dest))
        # A reader denying rename of any old target prevents all new installs.
        originals = {target for _, target in backups}
        for fresh, dest in pending:
            fresh.replace(dest)
            if dest not in originals:
                new_files.append(dest)
    except BaseException as failure:
        failed = []
        for target in reversed(new_files):
            try:
                target.unlink(missing_ok=True)
            except OSError:
                failed.append(target)
        for backup, target in reversed(backups):
            try:
                backup.replace(target)
            except OSError:
                failed.append(target)
        if failed:
            raise RuntimeError(
                f"Rollback incomplete. Close the app using this file: {failed[0]}. "
                f"Stop readers and recover from {journal}. See docs/ARCHITECTURE.md."
            ) from failure
        shutil.rmtree(journal)
        if isinstance(failure, PermissionError):
            raise PermissionError(
                f"Close the app using this file: {dest}. Refresh rolled back. Retry the build."
            ) from failure
        raise
    try:
        shutil.rmtree(journal)
    except OSError as exc:
        raise RuntimeError(
            f"Refresh installed. Close the app using this file: {exc.filename}. "
            f"Inspect {journal} before retrying."
        ) from exc
