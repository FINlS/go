import json
import os
import tempfile
import unittest

from go_logic import BLACK, WHITE, Game, GoError
from go_storage import load_game, load_records, save_game, save_log, save_record, top_records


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


class TestSavedGame(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "game.json")

    def test_round_trip_preserves_clocks_handicap_and_history(self):
        game = Game(13, "Аня", "Бот", handicap=3, time_limit=60)
        game.elapse(2.5)
        game.play(0, 0)
        game.elapse(4)
        game.pass_turn()
        final = game.snapshot()
        game.undo()
        save_game(self.path, game, "hard", True)

        loaded, mode, record_saved = load_game(self.path)
        self.assertEqual((mode, record_saved, loaded.handicap), ("hard", True, 3))
        self.assertEqual(loaded.names, game.names)
        self.assertEqual(loaded.snapshot(), game.snapshot())
        self.assertEqual(loaded.past, game.past)
        self.assertTrue(loaded.redo())
        self.assertEqual(loaded.snapshot(), final)
        self.assertTrue(loaded.undo())
        self.assertTrue(loaded.undo())
        self.assertEqual(loaded.turn, WHITE)
        self.assertEqual(loaded.remaining[WHITE], 57.5)

    def test_round_trip_finished_timeout(self):
        game = Game(9, time_limit=30)
        game.elapse(30)
        save_game(self.path, game)
        loaded, mode, record_saved = load_game(self.path)
        self.assertTrue(loaded.finished)
        self.assertEqual(loaded.winner(), (WHITE, None))
        self.assertEqual((mode, record_saved), ("hot", False))

    def test_round_trip_white_handicap(self):
        game = Game(9, handicap=3, handicap_color=WHITE)
        save_game(self.path, game)
        loaded, _, _ = load_game(self.path)
        self.assertEqual(loaded.handicap_color, WHITE)
        self.assertEqual(loaded.turn, BLACK)
        self.assertEqual(loaded.score(), game.score())

    def test_older_save_defaults_to_black_handicap(self):
        game = Game(9, handicap=3)
        save_game(self.path, game)
        with open(self.path, encoding="utf-8") as f:
            data = json.load(f)
        del data["handicap_color"]
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        loaded, _, _ = load_game(self.path)
        self.assertEqual(loaded.handicap_color, BLACK)
        self.assertEqual(loaded.score(), game.score())

    def test_invalid_save_is_rejected(self):
        save_game(self.path, Game(9))
        with open(self.path, encoding="utf-8") as f:
            data = json.load(f)
        data["state"]["board"][0][0] = 99
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        with self.assertRaisesRegex(GoError, "недопустимый файл"):
            load_game(self.path)


if __name__ == "__main__":
    unittest.main()
