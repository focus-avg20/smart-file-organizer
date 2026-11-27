from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from fileorg.config import load_categories, resolve_category
from fileorg.deduplicator import DeduplicationResult, remove_duplicates
from fileorg.scanner import iter_target_files

HISTORY_FILENAME = ".fileorg_history.json"


@dataclass(frozen=True)
class MoveAction:
    source: Path
    destination: Path
    category: str


@dataclass(frozen=True)
class OrganizeResult:
    actions: list[MoveAction]
    skipped: list[Path]
    dedup_result: DeduplicationResult | None
    history_file: Path | None
    dry_run: bool


@dataclass(frozen=True)
class UndoResult:
    restored: list[MoveAction]
    missing: list[Path]
    dry_run: bool


def _unique_destination(dest: Path, reserved: set[Path]) -> Path:
    if not dest.exists() and dest not in reserved:
        return dest

    stem = dest.stem
    suffix = dest.suffix
    parent = dest.parent
    counter = 1
    while True:
        candidate = parent / f"{stem}_{counter}{suffix}"
        if not candidate.exists() and candidate not in reserved:
            return candidate
        counter += 1


def _load_history(history_path: Path) -> list[list[dict[str, str]]]:
    if not history_path.is_file():
        return []
    data = json.loads(history_path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        return []
    return data


def _save_history(history_path: Path, batches: list[list[dict[str, str]]]) -> None:
    if not batches:
        if history_path.exists():
            history_path.unlink()
        return
    history_path.write_text(json.dumps(batches, indent=2, ensure_ascii=False), encoding="utf-8")


def organize_directory(
    root: Path,
    *,
    by_date: bool = False,
    recursive: bool = False,
    deduplicate: bool = False,
    dry_run: bool = True,
    config_path: Path | None = None,
) -> OrganizeResult:
    if not root.is_dir():
        raise NotADirectoryError(f"Not a directory: {root}")

    categories = load_categories(config_path)

    dedup_result: DeduplicationResult | None = None
    deleted_in_dry_run: set[Path] = set()
    if deduplicate:
        dedup_result = remove_duplicates(root, recursive=recursive, dry_run=dry_run)
        if dry_run:
            deleted_in_dry_run = set(dedup_result.deleted)

    actions: list[MoveAction] = []
    skipped: list[Path] = []
    reserved: set[Path] = set()

    for file_path in iter_target_files(root, recursive=recursive):
        if file_path in deleted_in_dry_run:
            continue

        category = resolve_category(file_path, categories)
        target_dir = root / category
        if by_date:
            mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
            target_dir = target_dir / mtime.strftime("%Y-%m")

        if file_path.parent == target_dir:
            skipped.append(file_path)
            continue

        dest = _unique_destination(target_dir / file_path.name, reserved)
        reserved.add(dest)
        actions.append(MoveAction(source=file_path, destination=dest, category=category))

    history_path = root / HISTORY_FILENAME
    written_history: Path | None = None

    if not dry_run and actions:
        batch_records: list[dict[str, str]] = []
        for action in actions:
            action.destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(action.source), str(action.destination))
            batch_records.append(
                {
                    "source": str(action.source),
                    "destination": str(action.destination),
                    "category": action.category,
                }
            )

        batches = _load_history(history_path)
        batches.append(batch_records)
        _save_history(history_path, batches)
        written_history = history_path

    return OrganizeResult(
        actions=actions,
        skipped=skipped,
        dedup_result=dedup_result,
        history_file=written_history,
        dry_run=dry_run,
    )


def _prune_empty_dirs(start_dir: Path, root: Path) -> None:
    current = start_dir
    while current != root and root in current.parents:
        try:
            current.rmdir()
        except OSError:
            break
        current = current.parent


def undo_last_organize(root: Path, *, dry_run: bool = False) -> UndoResult:
    if not root.is_dir():
        raise NotADirectoryError(f"Not a directory: {root}")

    history_path = root / HISTORY_FILENAME
    batches = _load_history(history_path)
    if not batches:
        return UndoResult(restored=[], missing=[], dry_run=dry_run)

    last_batch = batches[-1]
    restored: list[MoveAction] = []
    missing: list[Path] = []
    reserved: set[Path] = set()

    for item in reversed(last_batch):
        src = Path(item["source"])
        dst = Path(item["destination"])
        category = item.get("category", "")

        if not dst.exists():
            missing.append(dst)
            continue

        target = _unique_destination(src, reserved)
        reserved.add(target)
        action = MoveAction(source=dst, destination=target, category=category)
        restored.append(action)

        if not dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(dst), str(target))
            _prune_empty_dirs(dst.parent, root)

    if not dry_run:
        batches.pop()
        _save_history(history_path, batches)

    return UndoResult(restored=restored, missing=missing, dry_run=dry_run)
