import unittest
from unittest.mock import patch

from go_ai import LEVELS, choose_easy, choose_hard, choose_move
from go_logic import BLACK, WHITE, Game, GoError


def make_game(black, white, size=9):
    game = Game(size)
    for x, y in black:
        game.board[y][x] = BLACK
    for x, y in white:
        game.board[y][x] = WHITE
    return game


def full_white_board():
    white = []
    for y in range(9):
        for x in range(9):
            if (x, y) != (0, 0):
                white.append((x, y))
    game = make_game([], white)
    game.turn = WHITE
    return game


class TestChooseMove(unittest.TestCase):
    def test_levels(self):
        self.assertEqual(LEVELS, ("easy", "hard"))

    def test_unknown_level(self):
        with self.assertRaises(GoError):
            choose_move(Game(9), "genius")

    def test_finished_game(self):
        game = Game(9)
        game.pass_turn()
        game.pass_turn()
        with self.assertRaises(GoError):
            choose_move(game, "easy")

    def test_dispatch(self):
        game = Game(9)
        self.assertIn(choose_move(game, "easy"), game.legal_moves())
        self.assertIn(choose_move(game, "hard"), game.legal_moves())


class TestEasy(unittest.TestCase):
    def test_returns_legal_move(self):
        game = Game(9)
        for i in range(20):
            self.assertIn(choose_easy(game), game.legal_moves())

    def test_pass_when_no_moves(self):
        self.assertIsNone(choose_easy(full_white_board()))

    def test_may_pass_after_opponent_pass(self):
        game = Game(9)
        game.pass_turn()
        with patch("go_ai.random.random", return_value=0.1):
            self.assertIsNone(choose_easy(game))
        with patch("go_ai.random.random", return_value=0.9):
            self.assertIsNotNone(choose_easy(game))


class TestHard(unittest.TestCase):
    def test_captures_stone(self):
        game = make_game([(4, 4)], [(3, 4), (5, 4), (4, 3)])
        game.turn = WHITE
        self.assertEqual(choose_hard(game), (4, 5))

    def test_saves_own_stone_from_atari(self):
        game = make_game([(4, 3), (3, 4), (5, 4)], [(4, 4)])
        game.turn = WHITE
        self.assertEqual(choose_hard(game), (4, 5))

    def test_pass_when_no_moves(self):
        self.assertIsNone(choose_hard(full_white_board()))

    def test_pass_when_ahead_after_opponent_pass(self):
        game = make_game([], [(0, 0)])
        game.turn = WHITE
        game.passes = 1
        self.assertIsNone(choose_hard(game))

    def test_plays_when_ahead_but_opponent_did_not_pass(self):
        game = make_game([], [(0, 0)])
        game.turn = WHITE
        self.assertIsNotNone(choose_hard(game))

    def test_plays_when_behind_after_opponent_pass(self):
        game = make_game([(0, 0)], [])
        game.turn = WHITE
        game.passes = 1
        self.assertIsNotNone(choose_hard(game))


if __name__ == "__main__":
    unittest.main()
