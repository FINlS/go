import os
import tempfile
import unittest

from go_logic import Game
from go_storage import load_records, save_log, save_record, top_records


class TestRecords(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.folder.name, "records.txt")

    def tearDown(self):
        self.folder.cleanup()

    def test_missing_file(self):
        self.assertEqual(load_records(self.path), [])

    def test_save_and_load(self):
        save_record(self.path, "Аня", 9, 12.5)
        records = load_records(self.path)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0][0], "Аня")
        self.assertEqual(records[0][1], 9)
        self.assertEqual(records[0][2], 12.5)

    def test_semicolon_in_name(self):
        save_record(self.path, "А;ня", 9, 1.5)
        self.assertEqual(load_records(self.path)[0][0], "А,ня")

    def test_broken_lines_are_skipped(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("мусор\n")
            f.write("Аня;девять;3.5;сегодня\n")
            f.write("Боря;13;4.5;01.01.2026 10:00\n")
        records = load_records(self.path)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0][0], "Боря")

    def test_top_records(self):
        records = [("a", 9, 1.5, "d"), ("b", 9, 30.5, "d"), ("c", 9, 10.5, "d")]
        top = top_records(records, 2)
        self.assertEqual([r[0] for r in top], ["b", "c"])

    def test_top_records_default_limit(self):
        records = [("a", 9, float(i), "d") for i in range(15)]
        self.assertEqual(len(top_records(records)), 10)


class TestLog(unittest.TestCase):
    def test_empty_log_is_not_saved(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertIsNone(save_log(Game(9), folder))
            self.assertEqual(os.listdir(folder), [])

    def test_log_is_saved(self):
        game = Game(9, "Аня", "Боря")
        game.play(3, 5)
        with tempfile.TemporaryDirectory() as folder:
            path = save_log(game, folder)
            with open(path, encoding="utf-8") as f:
                text = f.read()
        self.assertIn("поле 9x9", text)
        self.assertIn("1. Аня (чёрные): D4", text)


if __name__ == "__main__":
    unittest.main()
