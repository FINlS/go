import unittest

from go_logic import (BLACK, EMPTY, KOMI, WHITE, Game, GoError, apply_move,
                      HANDICAP_KOMI, coord_name, copy_board, count_score, find_group, neighbors)


def make_game(black, white, size=9):
    game = Game(size)
    for x, y in black:
        game.board[y][x] = BLACK
    for x, y in white:
        game.board[y][x] = WHITE
    return game


class TestBoardFunctions(unittest.TestCase):
    def test_neighbors_corner(self):
        board = Game(9).board
        self.assertEqual(sorted(neighbors(board, 0, 0)), [(0, 1), (1, 0)])

    def test_neighbors_center(self):
        board = Game(9).board
        self.assertEqual(len(neighbors(board, 4, 4)), 4)

    def test_copy_board_is_independent(self):
        board = Game(9).board
        copy = copy_board(board)
        copy[0][0] = BLACK
        self.assertEqual(board[0][0], EMPTY)

    def test_find_group_and_liberties(self):
        game = make_game([(1, 1), (2, 1)], [])
        group, liberties = find_group(game.board, 1, 1)
        self.assertEqual(sorted(group), [(1, 1), (2, 1)])
        self.assertEqual(len(liberties), 6)

    def test_apply_move_captures_single_stone(self):
        game = make_game([(0, 1)], [(0, 0)])
        new_board, count = apply_move(game.board, 1, 0, BLACK)
        self.assertEqual(count, 1)
        self.assertEqual(new_board[0][0], EMPTY)

    def test_apply_move_captures_group(self):
        game = make_game([(2, 0), (0, 1)], [(0, 0), (1, 0)])
        new_board, count = apply_move(game.board, 1, 1, BLACK)
        self.assertEqual(count, 2)

    def test_apply_move_suicide_is_none(self):
        game = make_game([(0, 1), (1, 0)], [])
        self.assertIsNone(apply_move(game.board, 0, 0, WHITE))

    def test_move_with_capture_is_not_suicide(self):
        game = make_game([(2, 0), (1, 1), (0, 2)], [(1, 0), (0, 1)])
        new_board, count = apply_move(game.board, 0, 0, BLACK)
        self.assertEqual(count, 2)
        self.assertEqual(new_board[0][0], BLACK)


class TestScore(unittest.TestCase):
    def test_empty_board_gives_only_komi(self):
        score = count_score(Game(9).board)
        self.assertEqual(score, {BLACK: 0, WHITE: KOMI})

    def test_territory_is_counted(self):
        game = make_game([(x, 0) for x in range(9)], [])
        score = count_score(game.board)
        self.assertEqual(score[BLACK], 81)

    def test_neutral_area_is_not_counted(self):
        game = make_game([(0, 0)], [(8, 8)])
        score = count_score(game.board)
        self.assertEqual(score[BLACK], 1)
        self.assertEqual(score[WHITE], 1 + KOMI)


class TestGame(unittest.TestCase):
    def test_wrong_size(self):
        with self.assertRaises(GoError):
            Game(5)

    def test_coord_name(self):
        self.assertEqual(coord_name(9, 3, 5), "D4")
        self.assertEqual(coord_name(9, 8, 0), "J9")

    def test_first_move_changes_turn_and_log(self):
        game = Game(9, "Аня", "Боря")
        game.play(3, 5)
        self.assertEqual(game.turn, WHITE)
        self.assertEqual(game.log[0], "1. Аня (чёрные): D4")

    def test_play_returns_captured_count_and_logs_it(self):
        game = make_game([(0, 1)], [(0, 0)])
        count = game.play(1, 0)
        self.assertEqual(count, 1)
        self.assertEqual(game.captured[BLACK], 1)
        self.assertIn("взято камней: 1", game.log[0])

    def test_occupied_cell(self):
        game = Game(9)
        game.play(0, 0)
        with self.assertRaises(GoError):
            game.play(0, 0)

    def test_outside_field(self):
        game = Game(9)
        with self.assertRaises(GoError):
            game.play(-1, 0)
        with self.assertRaises(GoError):
            game.play(9, 0)

    def test_suicide_is_forbidden(self):
        game = make_game([(0, 1), (1, 0)], [])
        game.turn = WHITE
        with self.assertRaises(GoError):
            game.play(0, 0)

    def test_ko_rule(self):
        game = make_game([(1, 0), (0, 1), (1, 2)], [(1, 1), (2, 0), (3, 1), (2, 2)])
        game.play(2, 1)
        with self.assertRaises(GoError) as context:
            game.play(1, 1)
        self.assertEqual(str(context.exception), "правило ко")

    def test_ko_is_allowed_after_other_moves(self):
        game = make_game([(1, 0), (0, 1), (1, 2)], [(1, 1), (2, 0), (3, 1), (2, 2)])
        game.play(2, 1)
        game.play(7, 7)
        game.play(7, 6)
        self.assertEqual(game.play(1, 1), 1)

    def test_legal_moves_on_empty_board(self):
        self.assertEqual(len(Game(9).legal_moves()), 81)

    def test_two_passes_finish_game(self):
        game = Game(9)
        game.pass_turn()
        self.assertFalse(game.finished)
        game.pass_turn()
        self.assertTrue(game.finished)
        self.assertIn("Победили", game.log[-1])

    def test_move_resets_passes(self):
        game = Game(9)
        game.pass_turn()
        game.play(0, 0)
        game.pass_turn()
        self.assertFalse(game.finished)

    def test_no_moves_after_finish(self):
        game = Game(9)
        game.pass_turn()
        game.pass_turn()
        with self.assertRaises(GoError):
            game.play(0, 0)
        with self.assertRaises(GoError):
            game.pass_turn()

    def test_winner_on_empty_board_is_white_because_of_komi(self):
        winner, diff = Game(9).winner()
        self.assertEqual(winner, WHITE)
        self.assertEqual(diff, KOMI)

    def test_black_can_win(self):
        game = make_game([(x, 0) for x in range(9)], [])
        winner, diff = game.winner()
        self.assertEqual(winner, BLACK)
        self.assertEqual(diff, 81 - KOMI)

    def test_result_text(self):
        text = Game(9, "Аня", "Боря").result_text()
        self.assertIn("Боря", text)
        self.assertIn("белые", text)


class TestGameOptions(unittest.TestCase):
    def test_handicap_setup_for_each_size_and_count(self):
        for size in (9, 13, 19):
            for count in range(2, 10):
                for color, opponent in ((BLACK, WHITE), (WHITE, BLACK)):
                    with self.subTest(size=size, count=count, color=color):
                        game = Game(size, handicap=count, handicap_color=color)
                        self.assertEqual(sum(row.count(color) for row in game.board), count)
                        self.assertFalse(any(opponent in row for row in game.board))
                        self.assertEqual(game.turn, opponent)
                        self.assertEqual(game.score()[opponent], HANDICAP_KOMI)
                        self.assertEqual(game.board[size // 2][size // 2], color if count in (5, 7, 9) else EMPTY)
                        self.assertFalse(game.undo())

    def test_handicap_color_is_ignored_without_handicap(self):
        game = Game(9, handicap_color=WHITE)
        self.assertEqual(game.turn, BLACK)
        self.assertEqual(game.score(), {BLACK: 0, WHITE: KOMI})

    def test_invalid_options(self):
        with self.assertRaises(GoError):
            Game(9, handicap=1)
        with self.assertRaises(GoError):
            Game(9, handicap=2, handicap_color=EMPTY)
        with self.assertRaises(GoError):
            Game(9, time_limit=-1)

    def test_clock_switches_and_timeout_overrides_score(self):
        game = Game(9, time_limit=10)
        self.assertFalse(game.elapse(3))
        game.play(0, 0)
        self.assertFalse(game.elapse(2))
        self.assertEqual(game.remaining, {BLACK: 7, WHITE: 8})
        game.pass_turn()
        self.assertGreater(game.score()[BLACK], game.score()[WHITE])
        self.assertTrue(game.elapse(7))
        self.assertEqual(game.winner(), (WHITE, None))
        self.assertIn("Время истекло", game.log[-1])
        self.assertFalse(game.elapse(1))
        self.assertTrue(game.undo())
        self.assertEqual(game.remaining, {BLACK: 7, WHITE: 8})
        self.assertTrue(game.redo())
        self.assertTrue(game.finished)

    def test_history_restores_ko_capture_and_log(self):
        game = make_game([(1, 0), (0, 1), (1, 2)], [(1, 1), (2, 0), (3, 1), (2, 2)])
        initial = game.snapshot()
        game.play(2, 1)
        captured = game.snapshot()
        self.assertEqual(game.captured[BLACK], 1)
        self.assertTrue(game.undo())
        self.assertEqual(game.snapshot(), initial)
        self.assertTrue(game.redo())
        self.assertEqual(game.snapshot(), captured)
        with self.assertRaisesRegex(GoError, "правило ко"):
            game.play(1, 1)

    def test_undo_finishing_pass_and_branch_clears_redo(self):
        game = Game(9)
        game.pass_turn()
        game.pass_turn()
        self.assertTrue(game.finished)
        self.assertTrue(game.undo())
        self.assertFalse(game.finished)
        self.assertEqual(game.passes, 1)
        self.assertEqual(len(game.log), 1)
        self.assertTrue(game.redo())
        self.assertTrue(game.finished)
        game.undo()
        game.play(0, 0)
        self.assertFalse(game.redo())
        self.assertEqual(game.passes, 0)


if __name__ == "__main__":
    unittest.main()
