from __future__ import annotations

from pathlib import Path
from typing import Annotated, Optional

import typer
from rich.console import Console
from rich.table import Table

from fileorg import __version__
from fileorg.config import load_categories
from fileorg.deduplicator import remove_duplicates
from fileorg.organizer import organize_directory, undo_last_organize

app = typer.Typer(
    name="fileorg",
    help="Sort files by category/date and remove duplicate files.",
    no_args_is_help=True,
)
console = Console()


def _format_bytes(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024.0 or unit == "TB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024.0
    return f"{size} B"


def _rel(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


@app.command()
def version() -> None:
    console.print(f"fileorg {__version__}")


@app.command()
def organize(
    path: Annotated[Path, typer.Argument(help="Target directory to organize.")],
    by_date: Annotated[bool, typer.Option("--by-date", help="Subdivide categories into YYYY-MM folders.")] = False,
    recursive: Annotated[bool, typer.Option("--recursive", "-r", help="Include files inside subdirectories.")] = False,
    deduplicate: Annotated[bool, typer.Option("--deduplicate", "-d", help="Remove duplicate files before sorting.")] = False,
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Preview changes without modifying any files.")] = False,
    config: Annotated[Optional[Path], typer.Option("--config", "-c", help="Path to custom categories JSON file.")] = None,
) -> None:
    target = path.expanduser().resolve()
    try:
        result = organize_directory(
            target,
            by_date=by_date,
            recursive=recursive,
            deduplicate=deduplicate,
            dry_run=dry_run,
            config_path=config,
        )
    except (NotADirectoryError, FileNotFoundError, ValueError) as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    mode_label = "[yellow]DRY RUN[/yellow]" if result.dry_run else "[green]APPLIED[/green]"
    console.print(f"Mode: {mode_label} | Target: [cyan]{target}[/cyan]")

    if result.dedup_result and result.dedup_result.deleted:
        verb = "Would remove" if result.dry_run else "Removed"
        reclaimed = _format_bytes(result.dedup_result.bytes_reclaimed)
        console.print(
            f"{verb} [bold]{len(result.dedup_result.deleted)}[/bold] duplicate file(s) "
            f"({reclaimed})."
        )

    if not result.actions:
        console.print("[green]Nothing to organize.[/green]")
        return

    table = Table(title="Planned Moves" if result.dry_run else "Completed Moves")
    table.add_column("Category", style="magenta")
    table.add_column("Source", style="dim")
    table.add_column("Destination", style="cyan")

    for action in result.actions:
        table.add_row(action.category, _rel(action.source, target), _rel(action.destination, target))

    console.print(table)
    summary_verb = "Would move" if result.dry_run else "Moved"
    console.print(f"{summary_verb} [bold]{len(result.actions)}[/bold] file(s).")


@app.command()
def duplicates(
    path: Annotated[Path, typer.Argument(help="Directory to scan for duplicate files.")],
    recursive: Annotated[bool, typer.Option("--recursive", "-r", help="Scan subdirectories recursively.")] = False,
    delete: Annotated[bool, typer.Option("--delete", help="Delete redundant copies (keeps one per group).")] = False,
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Preview deletions without removing files.")] = False,
) -> None:
    target = path.expanduser().resolve()
    effective_dry_run = dry_run or not delete

    try:
        result = remove_duplicates(target, recursive=recursive, dry_run=effective_dry_run)
    except NotADirectoryError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    if not result.groups:
        console.print("[green]No duplicate files found.[/green]")
        return

    table = Table(title="Duplicate Files (SHA-256)")
    table.add_column("Size", justify="right", style="green")
    table.add_column("Keep", style="cyan")
    table.add_column("Duplicates", style="yellow")

    for group in result.groups:
        dup_list = "\n".join(_rel(p, target) for p in group.duplicates)
        table.add_row(_format_bytes(group.size_bytes), _rel(group.keep, target), dup_list)

    console.print(table)
    reclaimed = _format_bytes(result.bytes_reclaimed)
    if effective_dry_run:
        console.print(
            f"Found [bold]{len(result.deleted)}[/bold] duplicate(s) totaling {reclaimed}. "
            "Pass [bold]--delete[/bold] to remove them."
        )
    else:
        console.print(f"Deleted [bold]{len(result.deleted)}[/bold] duplicate(s), reclaimed {reclaimed}.")


@app.command()
def undo(
    path: Annotated[Path, typer.Argument(help="Directory whose last organize run should be reverted.")],
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Preview undo without moving files.")] = False,
) -> None:
    target = path.expanduser().resolve()
    try:
        result = undo_last_organize(target, dry_run=dry_run)
    except NotADirectoryError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    if not result.restored and not result.missing:
        console.print("[yellow]No organize history found to undo.[/yellow]")
        return

    verb = "Would restore" if result.dry_run else "Restored"
    console.print(f"{verb} [bold]{len(result.restored)}[/bold] file(s).")
    if result.missing:
        console.print(f"[yellow]Skipped {len(result.missing)} missing file(s).[/yellow]")


@app.command()
def categories(
    config: Annotated[Optional[Path], typer.Option("--config", "-c", help="Optional custom categories JSON file.")] = None,
) -> None:
    try:
        mapping = load_categories(config)
    except (FileNotFoundError, ValueError) as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    table = Table(title="File Categories")
    table.add_column("Category", style="magenta")
    table.add_column("Extensions", style="cyan")

    for category, exts in mapping.items():
        table.add_row(category, ", ".join(sorted(exts)))

    console.print(table)


if __name__ == "__main__":
    app()
