from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

from fileorg.organizer import HISTORY_FILENAME, organize_directory, undo_last_organize


def test_organize_dry_run_makes_no_changes(tmp_path: Path) -> None:
    img = tmp_path / "pic.png"
    doc = tmp_path / "essay.docx"
    unknown = tmp_path / "README"
    img.write_bytes(b"png")
    doc.write_bytes(b"doc")
    unknown.write_bytes(b"raw")

    result = organize_directory(tmp_path, dry_run=True)
    assert len(result.actions) == 3
    assert result.history_file is None
    assert img.exists()
    assert doc.exists()
    assert unknown.exists()
    assert not (tmp_path / "Images").exists()


def test_organize_by_category_and_undo(tmp_path: Path) -> None:
    img = tmp_path / "vacation.jpg"
    code = tmp_path / "script.py"
    archive = tmp_path / "backup.zip"
    img.write_bytes(b"jpg")
    code.write_bytes(b"print('hi')")
    archive.write_bytes(b"zip")

    result = organize_directory(tmp_path, dry_run=False)
    assert len(result.actions) == 3
    assert (tmp_path / "Images" / "vacation.jpg").is_file()
    assert (tmp_path / "Code" / "script.py").is_file()
    assert (tmp_path / "Archives" / "backup.zip").is_file()
    assert (tmp_path / HISTORY_FILENAME).is_file()

    undo_res = undo_last_organize(tmp_path, dry_run=False)
    assert len(undo_res.restored) == 3
    assert img.is_file()
    assert code.is_file()
    assert archive.is_file()
    assert not (tmp_path / "Images").exists()
    assert not (tmp_path / HISTORY_FILENAME).exists()


def test_organize_by_date_and_collision_handling(tmp_path: Path) -> None:
    existing_dir = tmp_path / "Documents" / "2026-05"
    existing_dir.mkdir(parents=True)
    existing_file = existing_dir / "notes.txt"
    existing_file.write_text("existing", encoding="utf-8")

    incoming = tmp_path / "notes.txt"
    incoming.write_text("new-notes", encoding="utf-8")
    may_ts = datetime(2026, 5, 10, 12, 0).timestamp()
    os.utime(incoming, (may_ts, may_ts))

    result = organize_directory(tmp_path, by_date=True, dry_run=False)
    assert len(result.actions) == 1
    assert existing_file.read_text(encoding="utf-8") == "existing"
    assert (existing_dir / "notes_1.txt").read_text(encoding="utf-8") == "new-notes"


def test_organize_with_deduplicate_and_custom_config(tmp_path: Path) -> None:
    target_dir = tmp_path / "library"
    target_dir.mkdir()
    config_file = tmp_path / "custom.json"
    config_file.write_text(json.dumps({"Books": [".epub"]}), encoding="utf-8")

    book = target_dir / "dune.epub"
    book_dup = target_dir / "dune (copy).epub"
    book.write_bytes(b"book-bytes")
    book_dup.write_bytes(b"book-bytes")

    result = organize_directory(
        target_dir,
        deduplicate=True,
        dry_run=False,
        config_path=config_file,
    )

    assert result.dedup_result is not None
    assert len(result.dedup_result.deleted) == 1
    assert (target_dir / "Books" / "dune.epub").is_file()
    assert not (target_dir / "Books" / "dune (copy).epub").exists()


def test_organize_recursive_skips_hidden_directories(tmp_path: Path) -> None:
    git_dir = tmp_path / ".git"
    git_dir.mkdir()
    (git_dir / "config").write_text("git-config", encoding="utf-8")

    nested = tmp_path / "nested"
    nested.mkdir()
    photo = nested / "avatar.png"
    photo.write_bytes(b"png")

    result = organize_directory(tmp_path, recursive=True, dry_run=False)
    assert len(result.actions) == 1
    assert (tmp_path / "Images" / "avatar.png").is_file()
    assert (git_dir / "config").is_file()
