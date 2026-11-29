from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from fileorg.cli import app

runner = CliRunner()


def test_cli_organize_duplicates_and_undo(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("same", encoding="utf-8")
    (tmp_path / "a_copy.txt").write_text("same", encoding="utf-8")
    (tmp_path / "image.png").write_bytes(b"img")

    dry_res = runner.invoke(app, ["organize", str(tmp_path), "--dry-run"])
    assert dry_res.exit_code == 0
    assert "DRY RUN" in dry_res.output

    dup_res = runner.invoke(app, ["duplicates", str(tmp_path), "--delete"])
    assert dup_res.exit_code == 0
    assert "Deleted 1 duplicate(s)" in dup_res.output

    org_res = runner.invoke(app, ["organize", str(tmp_path)])
    assert org_res.exit_code == 0
    assert (tmp_path / "Documents" / "a.txt").is_file()
    assert (tmp_path / "Images" / "image.png").is_file()

    undo_res = runner.invoke(app, ["undo", str(tmp_path)])
    assert undo_res.exit_code == 0
    assert "Restored 2 file(s)" in undo_res.output
    assert (tmp_path / "a.txt").is_file()
    assert (tmp_path / "image.png").is_file()


def test_cli_categories_command() -> None:
    res = runner.invoke(app, ["categories"])
    assert res.exit_code == 0
    assert "Images" in res.output
    assert "Documents" in res.output
