from __future__ import annotations

from pathlib import Path

from fileorg.deduplicator import compute_file_hash, find_duplicates, remove_duplicates


def test_compute_file_hash_consistent(tmp_path: Path) -> None:
    file_a = tmp_path / "a.bin"
    file_b = tmp_path / "b.bin"
    file_a.write_bytes(b"identical payload")
    file_b.write_bytes(b"identical payload")

    assert compute_file_hash(file_a) == compute_file_hash(file_b)


def test_find_duplicates_keeps_shortest_name(tmp_path: Path) -> None:
    original = tmp_path / "report.pdf"
    copy = tmp_path / "report (1).pdf"
    unique = tmp_path / "notes.txt"

    original.write_bytes(b"pdf-content-123")
    copy.write_bytes(b"pdf-content-123")
    unique.write_bytes(b"different-text")

    groups = find_duplicates(tmp_path)
    assert len(groups) == 1
    assert groups[0].keep == original
    assert groups[0].duplicates == [copy]
    assert groups[0].size_bytes == len(b"pdf-content-123")


def test_find_duplicates_ignores_empty_and_hidden_files(tmp_path: Path) -> None:
    (tmp_path / "empty1.txt").write_bytes(b"")
    (tmp_path / "empty2.txt").write_bytes(b"")
    (tmp_path / ".hidden1").write_bytes(b"same")
    (tmp_path / ".hidden2").write_bytes(b"same")

    assert find_duplicates(tmp_path) == []


def test_remove_duplicates_dry_run_vs_real(tmp_path: Path) -> None:
    f1 = tmp_path / "photo.png"
    f2 = tmp_path / "photo_copy.png"
    payload = b"\x89PNG-data" * 10
    f1.write_bytes(payload)
    f2.write_bytes(payload)

    dry = remove_duplicates(tmp_path, dry_run=True)
    assert dry.dry_run is True
    assert dry.deleted == [f2]
    assert dry.bytes_reclaimed == len(payload)
    assert f1.exists() and f2.exists()

    real = remove_duplicates(tmp_path, dry_run=False)
    assert real.dry_run is False
    assert real.deleted == [f2]
    assert f1.exists()
    assert not f2.exists()
