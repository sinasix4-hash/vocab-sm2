#!/usr/bin/env python3
"""Lightweight SM-2 spaced repetition flashcard CLI with zero dependencies."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass, replace
from datetime import date, timedelta
import json
from pathlib import Path
import sys
from typing import List, Optional, Sequence


@dataclass
class Card:
    front: str
    back: str
    example: str = ""
    ease: float = 2.5
    interval: int = 0
    repetitions: int = 0
    due: str = ""


def sm2_update(card: Card, quality: int, today: Optional[date] = None) -> Card:
    """Return an updated Card scheduled via the SM-2 algorithm (quality 0-5)."""
    if not 0 <= quality <= 5:
        raise ValueError("Quality score must be between 0 and 5.")

    current_day = today or date.today()
    if quality < 3:
        repetitions = 0
        interval = 1
    else:
        if card.repetitions == 0:
            interval = 1
        elif card.repetitions == 1:
            interval = 6
        else:
            interval = max(1, round(card.interval * card.ease))
        repetitions = card.repetitions + 1

    new_ease = card.ease + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    ease = round(max(1.3, new_ease), 2)
    due = (current_day + timedelta(days=interval)).isoformat()
    return replace(card, ease=ease, interval=interval, repetitions=repetitions, due=due)


def is_due(card: Card, today: Optional[date] = None) -> bool:
    """Check whether a card is scheduled for review on or before today."""
    if not card.due:
        return True
    return date.fromisoformat(card.due) <= (today or date.today())


def load_deck(path: Path) -> List[Card]:
    """Load cards from a UTF-8 JSON deck file."""
    if not path.exists():
        raise FileNotFoundError(f"Deck file not found: {path}")
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("Deck JSON must be a list of card objects.")
    return [Card(**item) for item in raw]


def save_deck(path: Path, cards: Sequence[Card]) -> None:
    """Write cards back to a UTF-8 JSON deck file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [asdict(card) for card in cards]
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def cmd_review(args: argparse.Namespace) -> int:
    deck_path = Path(args.deck)
    cards = load_deck(deck_path)
    today = date.today()
    due_indices = [i for i, card in enumerate(cards) if is_due(card, today)]

    if not due_indices:
        print("No cards due today.")
        return 0

    print(f"{len(due_indices)} card(s) due. Press Enter to flip, or type 'q' to save and quit.")
    reviewed = 0
    try:
        for position, idx in enumerate(due_indices, start=1):
            card = cards[idx]
            print(f"\n[{position}/{len(due_indices)}] {card.front}")
            action = input("Show answer? (Enter / q): ").strip().lower()
            if action == "q":
                break

            print(f"Answer: {card.back}")
            if card.example:
                print(f"Example: {card.example}")

            while True:
                raw_score = input("Recall quality (0=blackout .. 5=perfect, q=quit): ").strip().lower()
                if raw_score == "q":
                    return 0
                if raw_score in {"0", "1", "2", "3", "4", "5"}:
                    cards[idx] = sm2_update(card, int(raw_score), today)
                    reviewed += 1
                    print(f"Next review in {cards[idx].interval} day(s) ({cards[idx].due}).")
                    break
                print("Please enter a number from 0 to 5, or 'q'.")
    except (KeyboardInterrupt, EOFError):
        print("\nSession interrupted.")
    finally:
        if reviewed:
            save_deck(deck_path, cards)
            print(f"Saved progress for {reviewed} card(s).")
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    deck_path = Path(args.deck)
    cards = load_deck(deck_path) if deck_path.exists() else []
    cards.append(Card(front=args.front.strip(), back=args.back.strip(), example=args.example.strip()))
    save_deck(deck_path, cards)
    print(f"Added card to {deck_path} (total: {len(cards)}).")
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    cards = load_deck(Path(args.deck))
    today = date.today()
    due_count = sum(1 for c in cards if is_due(c, today))
    learned_count = sum(1 for c in cards if c.repetitions > 0)
    avg_ease = (sum(c.ease for c in cards) / len(cards)) if cards else 0.0
    print(f"Total cards : {len(cards)}")
    print(f"Due today   : {due_count}")
    print(f"Learned     : {learned_count}")
    print(f"Average ease: {avg_ease:.2f}")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    cards = load_deck(Path(args.deck))
    if not cards:
        print("Deck is empty.")
        return 0
    for i, card in enumerate(cards, start=1):
        due_label = card.due if card.due else "new"
        print(f"{i:>3}. {card.front} -> {card.back} [reps={card.repetitions}, due={due_label}]")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vocab-sm2",
        description="CLI vocabulary trainer using the SM-2 spaced repetition algorithm.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_review = subparsers.add_parser("review", help="Review cards due today.")
    p_review.add_argument("deck", help="Path to a JSON deck file.")
    p_review.set_defaults(func=cmd_review)

    p_add = subparsers.add_parser("add", help="Add a new card to a deck.")
    p_add.add_argument("deck", help="Path to a JSON deck file.")
    p_add.add_argument("--front", required=True, help="Prompt word or phrase.")
    p_add.add_argument("--back", required=True, help="Translation or definition.")
    p_add.add_argument("--example", default="", help="Optional example sentence.")
    p_add.set_defaults(func=cmd_add)

    p_stats = subparsers.add_parser("stats", help="Show deck progress summary.")
    p_stats.add_argument("deck", help="Path to a JSON deck file.")
    p_stats.set_defaults(func=cmd_stats)

    p_list = subparsers.add_parser("list", help="List all cards in a deck.")
    p_list.add_argument("deck", help="Path to a JSON deck file.")
    p_list.set_defaults(func=cmd_list)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
