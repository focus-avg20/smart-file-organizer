from __future__ import annotations

import hashlib
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from fileorg.scanner import iter_target_files


@dataclass(frozen=True)
class DuplicateGroup:
    file_hash: str
    size_bytes: int
    keep: Path
    duplicates: list[Path]


@dataclass(frozen=True)
class DeduplicationResult:
    groups: list[DuplicateGroup]
    deleted: list[Path]
    bytes_reclaimed: int
    dry_run: bool


def compute_file_hash(path: Path, chunk_size: int = 65536) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def find_duplicates(
    root: Path,
    *,
    recursive: bool = False,
    min_size: int = 1,
) -> list[DuplicateGroup]:
    by_size: dict[int, list[Path]] = defaultdict(list)
    for file_path in iter_target_files(root, recursive=recursive):
        size = file_path.stat().st_size
        if size >= min_size:
            by_size[size].append(file_path)

    groups: list[DuplicateGroup] = []
    for size, same_size_files in sorted(by_size.items()):
        if len(same_size_files) < 2:
            continue

        by_hash: dict[str, list[Path]] = defaultdict(list)
        for file_path in same_size_files:
            by_hash[compute_file_hash(file_path)].append(file_path)

        for file_hash, matching_files in sorted(by_hash.items()):
            if len(matching_files) < 2:
                continue
            ordered = sorted(matching_files, key=lambda p: (len(p.name), len(str(p)), str(p)))
            groups.append(
                DuplicateGroup(
                    file_hash=file_hash,
                    size_bytes=size,
                    keep=ordered[0],
                    duplicates=ordered[1:],
                )
            )

    return groups


def remove_duplicates(
    root: Path,
    *,
    recursive: bool = False,
    dry_run: bool = True,
    min_size: int = 1,
) -> DeduplicationResult:
    groups = find_duplicates(root, recursive=recursive, min_size=min_size)
    deleted: list[Path] = []
    bytes_reclaimed = 0

    for group in groups:
        for dup in group.duplicates:
            if not dry_run:
                dup.unlink()
            deleted.append(dup)
            bytes_reclaimed += group.size_bytes

    return DeduplicationResult(
        groups=groups,
        deleted=deleted,
        bytes_reclaimed=bytes_reclaimed,
        dry_run=dry_run,
    )
