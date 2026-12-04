import os
import tempfile
import unittest

from typing_test import accuracy, evaluate, words_per_minute


class TypingTests(unittest.TestCase):
    def test_words_per_minute(self):
        self.assertEqual(words_per_minute(250, 60), 50.0)
        self.assertEqual(words_per_minute(100, 30), 40.0)

    def test_words_per_minute_validation(self):
        with self.assertRaises(ValueError):
            words_per_minute(10, 0)
        with self.assertRaises(ValueError):
            words_per_minute(-1, 10)

    def test_accuracy(self):
        self.assertEqual(accuracy(90, 100), 90.0)
        self.assertEqual(accuracy(0, 0), 0.0)

    def test_accuracy_validation(self):
        with self.assertRaises(ValueError):
            accuracy(11, 10)

    def test_evaluate(self):
        result = evaluate("helo", "hello")
        self.assertEqual(result["correct_characters"], 3)
        self.assertEqual(result["total_characters"], 5)
        self.assertFalse(result["exact_match"])
        self.assertTrue(evaluate("hello", "hello")["exact_match"])


class PickTextTests(unittest.TestCase):
    def test_pick_text_is_deterministic(self):
        import random

        from typing_test import SAMPLE_TEXTS, pick_text

        first = pick_text("easy", random.Random(3))
        second = pick_text("easy", random.Random(3))
        self.assertEqual(first, second)
        self.assertIn(first, SAMPLE_TEXTS["easy"])

    def test_pick_text_rejects_unknown_level(self):
        from typing_test import pick_text

        with self.assertRaises(ValueError):
            pick_text("impossible")


class BestTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.directory.name, "bests.json")

    def tearDown(self):
        self.directory.cleanup()

    def test_missing_file_returns_empty(self):
        from typing_test import load_bests

        self.assertEqual(load_bests(self.path), {})

    def test_first_score_is_stored(self):
        from typing_test import load_bests, record_best

        self.assertEqual(record_best(self.path, "easy", 42), 42)
        self.assertEqual(load_bests(self.path), {"easy": 42})

    def test_lower_score_does_not_replace(self):
        from typing_test import load_bests, record_best

        record_best(self.path, "easy", 50)
        self.assertEqual(record_best(self.path, "easy", 40), 50)
        self.assertEqual(load_bests(self.path), {"easy": 50})

    def test_higher_score_replaces(self):
        from typing_test import load_bests, record_best

        record_best(self.path, "easy", 50)
        self.assertEqual(record_best(self.path, "easy", 60), 60)
        self.assertEqual(load_bests(self.path), {"easy": 60})

    def test_unknown_level_raises(self):
        from typing_test import record_best

        with self.assertRaises(ValueError):
            record_best(self.path, "impossible", 50)

    def test_negative_wpm_raises(self):
        from typing_test import record_best

        with self.assertRaises(ValueError):
            record_best(self.path, "easy", -1)


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.directory.name, "history.csv")

    def tearDown(self):
        self.directory.cleanup()

    def test_roundtrip(self):
        from typing_test import history, log_result

        log_result(self.path, "easy", 42.5, 98.0, day="2026-01-02")
        self.assertEqual(
            history(self.path),
            [{"date": "2026-01-02", "level": "easy", "wpm": 42.5, "accuracy": 98.0}],
        )

    def test_defaults_to_today(self):
        from datetime import date

        from typing_test import history, log_result

        log_result(self.path, "medium", 30, 99)
        self.assertEqual(history(self.path)[0]["date"], date.today().isoformat())

    def test_validation_errors(self):
        from typing_test import log_result

        with self.assertRaises(ValueError):
            log_result(self.path, "impossible", 30, 99)
        with self.assertRaises(ValueError):
            log_result(self.path, "easy", -1, 99)
        with self.assertRaises(ValueError):
            log_result(self.path, "easy", 30, -1)
        with self.assertRaises(ValueError):
            log_result(self.path, "easy", 30, 101)

    def test_missing_file_returns_empty(self):
        from typing_test import history

        self.assertEqual(history(self.path), [])


class ClearHistoryTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.directory.name, "history.csv")

    def tearDown(self):
        self.directory.cleanup()

    def test_removes_existing_file(self):
        from typing_test import clear_history

        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write("date,level,wpm,accuracy\n")
        self.assertTrue(clear_history(self.path))
        self.assertFalse(os.path.exists(self.path))

    def test_missing_file_returns_false(self):
        from typing_test import clear_history

        self.assertFalse(clear_history(self.path))


class AverageWpmTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.directory.name, "history.csv")

    def tearDown(self):
        self.directory.cleanup()

    def test_average_all_rows(self):
        from typing_test import average_wpm, log_result

        log_result(self.path, "easy", 40, 98)
        log_result(self.path, "medium", 60, 97)
        log_result(self.path, "easy", 50, 99)
        self.assertEqual(average_wpm(self.path), 50.0)

    def test_average_filtered_by_level(self):
        from typing_test import average_wpm, log_result

        log_result(self.path, "easy", 40, 98)
        log_result(self.path, "medium", 60, 97)
        log_result(self.path, "easy", 55, 99)
        self.assertEqual(average_wpm(self.path, "easy"), 47.5)

    def test_missing_file_returns_zero(self):
        from typing_test import average_wpm

        self.assertEqual(average_wpm(self.path), 0.0)

    def test_unknown_level_returns_zero(self):
        from typing_test import average_wpm, log_result

        log_result(self.path, "easy", 40, 98)
        self.assertEqual(average_wpm(self.path, "hard"), 0.0)


class BestWpmTests(unittest.TestCase):
    def test_best_per_level(self):
        import os
        import tempfile

        from typing_test import best_wpm, log_result

        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "history.csv")
            log_result(path, "easy", 40.0, 95.0)
            log_result(path, "easy", 55.5, 97.0)
            log_result(path, "hard", 30.0, 90.0)
            self.assertEqual(best_wpm(path), {"easy": 55.5, "hard": 30.0})

    def test_missing_history(self):
        import os
        import tempfile

        from typing_test import best_wpm

        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(best_wpm(os.path.join(directory, "none.csv")), {})


class LevelSummaryTests(unittest.TestCase):
    def test_summarizes_levels(self):
        import os
        import tempfile

        from typing_test import level_summary, log_result

        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "history.csv")
            log_result(path, "easy", 40.0, 98.0)
            log_result(path, "easy", 55.5, 97.0)
            log_result(path, "medium", 60.0, 96.0)
            self.assertEqual(
                level_summary(path),
                {
                    "easy": {
                        "sessions": 2,
                        "average_wpm": 47.8,
                        "average_accuracy": 97.5,
                        "best_wpm": 55.5,
                    },
                    "medium": {
                        "sessions": 1,
                        "average_wpm": 60.0,
                        "average_accuracy": 96.0,
                        "best_wpm": 60.0,
                    },
                },
            )

    def test_missing_file_returns_empty(self):
        import os
        import tempfile

        from typing_test import level_summary

        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(level_summary(os.path.join(directory, "none.csv")), {})


if __name__ == "__main__":
    unittest.main()
