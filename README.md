# vocab-sm2

A lightweight, zero-dependency Python CLI for practicing vocabulary with the **SM-2 spaced repetition** algorithm. Decks are stored as readable UTF-8 JSON files so you can version-control, share, or edit them anywhere.

## Features

- Pure Python 3.9+ standard library (no third-party packages required)
- Standard SM-2 interval and ease-factor scheduling (0–5 recall scale)
- Safe mid-session quitting (`q` or `Ctrl+C` saves reviewed progress)
- UTF-8 JSON decks supporting any language pair
- Built-in unit tests and GitHub Actions CI

## Quick Start

```bash
git clone https://github.com/sinasix4-hash/vocab-sm2.git
cd vocab-sm2

# Review cards due today
python3 vocab_sm2.py review decks/en-tr.json

# Add a new card (creates the deck file if it does not exist)
python3 vocab_sm2.py add decks/en-tr.json \
  --front "ubiquitous" \
  --back "her yerde bulunan" \
  --example "Smartphones are ubiquitous today."

# Check progress summary
python3 vocab_sm2.py stats decks/en-tr.json

# List all cards and next due dates
python3 vocab_sm2.py list decks/en-tr.json
```

Optional editable install to expose the `vocab-sm2` command:

```bash
pip install -e .
vocab-sm2 stats decks/en-tr.json
```

## Deck Format

Each deck is a JSON array of card objects. Only `front` and `back` are required when adding new cards:

```json
[
  {
    "front": "concise",
    "back": "özlü, kısa ve net",
    "example": "Keep explanations concise."
  }
]
```

Scheduling metadata (`ease`, `interval`, `repetitions`, `due`) is filled in automatically after your first review.

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT © 2026 Muhammet Ali Güler
