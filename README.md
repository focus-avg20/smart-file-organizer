# smart-file-organizer

CLI tool (`fileorg`) to sort files into folders by category or date and find/remove duplicate files by SHA-256 hash.

## Features

- Sort files into `Images`, `Documents`, `Archives`, `Audio`, `Video`, `Code`, `Executables`, and `Other`
- Optional `YYYY-MM` date subfolders (`--by-date`)
- Duplicate detection using file size + SHA-256 (`--deduplicate` or `fileorg duplicates`)
- Preview mode (`--dry-run`)
- Name collision handling (`file_1.txt`, `file_2.txt`)
- Undo last run (`fileorg undo`) via `.fileorg_history.json`
- Custom category rules via JSON (`--config`)

## Installation

```bash
git clone https://github.com/focus-avg20/smart-file-organizer.git
cd smart-file-organizer
python -m venv .venv
source .venv/bin/activate  # Windows: .\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

## Usage

```bash
fileorg organize ~/Downloads --dry-run
fileorg organize ~/Downloads --by-date --deduplicate
fileorg duplicates ~/Documents --recursive
fileorg duplicates ~/Documents --recursive --delete
fileorg undo ~/Downloads
```

Custom config (`categories.json`):

```json
{
  "Books": [".epub", ".fb2", ".mobi"],
  "Design": [".fig", ".psd", ".ai"]
}
```

```bash
fileorg organize ~/Downloads --config categories.json
```

## Tests

```bash
pytest -v
```

## License

[MIT](LICENSE)
