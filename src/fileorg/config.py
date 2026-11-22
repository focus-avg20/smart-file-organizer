from __future__ import annotations

import json
from pathlib import Path

OTHER_CATEGORY = "Other"

DEFAULT_CATEGORIES: dict[str, tuple[str, ...]] = {
    "Images": (".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".bmp", ".ico", ".heic", ".tiff"),
    "Documents": (".pdf", ".doc", ".docx", ".txt", ".md", ".rtf", ".odt", ".csv", ".xls", ".xlsx", ".ppt", ".pptx"),
    "Archives": (".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"),
    "Audio": (".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a"),
    "Video": (".mp4", ".mkv", ".avi", ".mov", ".webm", ".wmv"),
    "Code": (".py", ".js", ".ts", ".html", ".css", ".json", ".yaml", ".yml", ".toml", ".sql", ".sh", ".ps1", ".c", ".cpp", ".java", ".go", ".rs"),
    "Executables": (".exe", ".msi", ".dmg", ".deb", ".rpm", ".appimage"),
}


def _normalize_ext(ext: str) -> str:
    cleaned = ext.strip().lower()
    if not cleaned:
        return ""
    return cleaned if cleaned.startswith(".") else f".{cleaned}"


def load_categories(config_path: Path | None = None) -> dict[str, set[str]]:
    categories: dict[str, set[str]] = {
        name: {_normalize_ext(ext) for ext in exts if _normalize_ext(ext)}
        for name, exts in DEFAULT_CATEGORIES.items()
    }

    if config_path is None:
        return categories

    if not config_path.is_file():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    raw = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Config JSON must map category names to lists of file extensions.")

    for category, exts in raw.items():
        if not isinstance(category, str) or not isinstance(exts, list):
            raise ValueError(f"Invalid config entry for category {category!r}: expected list of extensions.")
        normalized = {_normalize_ext(str(ext)) for ext in exts if _normalize_ext(str(ext))}
        if normalized:
            categories[category] = normalized

    return categories


def resolve_category(file_path: Path, categories: dict[str, set[str]]) -> str:
    suffix = file_path.suffix.lower()
    if not suffix:
        return OTHER_CATEGORY

    for category, extensions in categories.items():
        if suffix in extensions:
            return category

    return OTHER_CATEGORY
