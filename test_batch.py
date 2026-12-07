import unittest

from go_batch import format_batch, play_ai_game, run_batch
from go_logic import GoError


class TestBatch(unittest.TestCase):
    def test_play_ai_game_finishes(self):
        for levels in [("easy", "easy"), ("easy", "hard"), ("hard", "hard")]:
            game = play_ai_game(9, levels[0], levels[1])
            self.assertTrue(game.finished)

    def test_run_batch_stats(self):
        stats = run_batch(3, 9, "easy", "hard")
        self.assertEqual(stats["games"], 3)
        self.assertEqual(stats["black_wins"] + stats["white_wins"], 3)
        self.assertGreater(stats["average_moves"], 0)

    def test_wrong_count(self):
        with self.assertRaises(GoError):
            run_batch(0, 9, "easy", "hard")

    def test_wrong_level(self):
        with self.assertRaises(GoError):
            run_batch(1, 9, "easy", "genius")

    def test_format_batch(self):
        stats = run_batch(2, 9, "easy", "easy")
        text = format_batch(stats)
        self.assertIn("партий: 2", text)
        self.assertIn("Среднее число ходов", text)


if __name__ == "__main__":
    unittest.main()
