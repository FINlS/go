from go_ai import choose_move
from go_logic import BLACK, WHITE, Game, GoError

MAX_MOVES = 1000


def play_ai_game(size, black_level, white_level):
    game = Game(size, "Компьютер " + black_level, "Компьютер " + white_level, history=False)
    levels = {BLACK: black_level, WHITE: white_level}
    count = 0
    while not game.finished and count < MAX_MOVES:
        move = choose_move(game, levels[game.turn])
        if move is None:
            game.pass_turn()
        else:
            game.play(move[0], move[1])
        count += 1
    while not game.finished:
        game.pass_turn()
    return game


def run_batch(count, size, black_level, white_level):
    if count <= 0:
        raise GoError("число партий должно быть положительным")
    black_wins = 0
    white_wins = 0
    total_moves = 0
    for i in range(count):
        game = play_ai_game(size, black_level, white_level)
        winner, diff = game.winner()
        if winner == BLACK:
            black_wins += 1
        else:
            white_wins += 1
        total_moves += game.move_number
    return {
        "games": count,
        "size": size,
        "black": black_level,
        "white": white_level,
        "black_wins": black_wins,
        "white_wins": white_wins,
        "average_moves": total_moves / count,
    }


def format_batch(stats):
    text = "Поле " + str(stats["size"]) + "x" + str(stats["size"]) + ", партий: " + str(stats["games"]) + "\n"
    text += "Чёрные (" + stats["black"] + ") выиграли: " + str(stats["black_wins"]) + "\n"
    text += "Белые (" + stats["white"] + ") выиграли: " + str(stats["white_wins"]) + "\n"
    text += "Среднее число ходов: " + str(round(stats["average_moves"], 1))
    return text
