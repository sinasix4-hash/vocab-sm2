from datetime import date
from pathlib import Path
import tempfile
import unittest

from vocab_sm2 import Card, is_due, load_deck, save_deck, sm2_update


class TestSM2(unittest.TestCase):
    def test_first_pass_sets_one_day_interval(self) -> None:
        card = Card(front="resilient", back="dayanıklı")
        updated = sm2_update(card, quality=4, today=date(2026, 12, 21))
        self.assertEqual(updated.interval, 1)
        self.assertEqual(updated.repetitions, 1)
        self.assertEqual(updated.ease, 2.5)
        self.assertEqual(updated.due, "2026-12-22")

    def test_second_and_third_pass_intervals(self) -> None:
        card = Card(front="concise", back="özlü")
        card = sm2_update(card, quality=4, today=date(2026, 12, 21))
        card = sm2_update(card, quality=4, today=date(2026, 12, 22))
        self.assertEqual(card.interval, 6)
        self.assertEqual(card.repetitions, 2)
        self.assertEqual(card.due, "2026-12-28")

        card = sm2_update(card, quality=5, today=date(2026, 12, 28))
        self.assertEqual(card.interval, 15)
        self.assertEqual(card.repetitions, 3)
        self.assertEqual(card.ease, 2.6)
        self.assertEqual(card.due, "2027-01-12")

    def test_failed_review_resets_repetitions(self) -> None:
        card = Card(front="ubiquitous", back="her yerde bulunan", ease=2.5, interval=6, repetitions=2)
        updated = sm2_update(card, quality=2, today=date(2026, 12, 21))
        self.assertEqual(updated.repetitions, 0)
        self.assertEqual(updated.interval, 1)
        self.assertEqual(updated.ease, 2.18)
        self.assertEqual(updated.due, "2026-12-22")

    def test_ease_never_drops_below_minimum(self) -> None:
        card = Card(front="ambiguous", back="belirsiz")
        for _ in range(10):
            card = sm2_update(card, quality=0, today=date(2026, 12, 21))
        self.assertEqual(card.ease, 1.3)

    def test_invalid_quality_raises(self) -> None:
        card = Card(front="pragmatic", back="faydacı")
        with self.assertRaises(ValueError):
            sm2_update(card, quality=6)
        with self.assertRaises(ValueError):
            sm2_update(card, quality=-1)

    def test_is_due_handles_empty_past_and_future(self) -> None:
        today = date(2026, 12, 21)
        self.assertTrue(is_due(Card(front="a", back="b", due=""), today))
        self.assertTrue(is_due(Card(front="a", back="b", due="2026-12-20"), today))
        self.assertTrue(is_due(Card(front="a", back="b", due="2026-12-21"), today))
        self.assertFalse(is_due(Card(front="a", back="b", due="2026-12-22"), today))

    def test_load_and_save_deck_roundtrip(self) -> None:
        sample = [
            Card(front="acquire", back="edinmek, öğrenmek", example="She wants to acquire new skills."),
            Card(front="observe", back="gözlemlemek", ease=2.6, interval=6, repetitions=2, due="2026-12-27"),
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            deck_path = Path(tmpdir) / "deck.json"
            save_deck(deck_path, sample)
            loaded = load_deck(deck_path)
        self.assertEqual(loaded, sample)


if __name__ == "__main__":
    unittest.main()
