from __future__ import annotations

from pathlib import Path

IGNORED_NAMES = {".fileorg_history.json", "__pycache__"}


def _is_hidden_relative(path: Path, root: Path) -> bool:
    rel_parts = path.relative_to(root).parts
    return any(part.startswith(".") or part in IGNORED_NAMES for part in rel_parts)


def iter_target_files(root: Path, *, recursive: bool = False) -> list[Path]:
    if not root.is_dir():
        raise NotADirectoryError(f"Not a directory: {root}")

    iterator = root.rglob("*") if recursive else root.iterdir()
    files: list[Path] = []
    for entry in sorted(iterator):
        if entry.is_symlink() or not entry.is_file():
            continue
        if _is_hidden_relative(entry, root):
            continue
        files.append(entry)
    return files
