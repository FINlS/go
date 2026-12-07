import random

from go_logic import GoError, find_group, neighbors

LEVELS = ("easy", "hard")


def choose_easy(game):
    moves = game.legal_moves()
    if len(moves) == 0:
        return None
    if game.passes == 1 and random.random() < 0.5:
        return None
    return random.choice(moves)


def choose_hard(game):
    color = game.turn
    enemy = 3 - color
    board = game.board
    center = (game.size - 1) / 2
    best_score = -1000
    best_move = None
    for y in range(game.size):
        for x in range(game.size):
            result, reason = game.check_move(x, y, color)
            if result is None:
                continue
            new_board, count = result
            score = count * 10
            group, liberties = find_group(new_board, x, y)
            if len(liberties) == 1:
                score -= 8
            around = neighbors(board, x, y)
            own = 0
            for nx, ny in around:
                if new_board[ny][nx] == enemy:
                    g, l = find_group(new_board, nx, ny)
                    if len(l) == 1:
                        score += 4
                if board[ny][nx] == color:
                    own += 1
                    g, l = find_group(board, nx, ny)
                    if len(l) == 1:
                        score += 6
            if own == len(around):
                score -= 20
            score -= (abs(x - center) + abs(y - center)) * 0.2
            score += random.random()
            if score > best_score:
                best_score = score
                best_move = (x, y)
    if best_move is None or best_score < -10:
        return None
    if game.passes == 1:
        points = game.score()
        if points[color] > points[enemy]:
            return None
    return best_move


def choose_move(game, level):
    if game.finished:
        raise GoError("игра уже окончена")
    if level == "easy":
        return choose_easy(game)
    if level == "hard":
        return choose_hard(game)
    raise GoError("неизвестный уровень компьютера: " + str(level))
