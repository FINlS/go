import datetime
import json
import math
import os

from go_ai import LEVELS
from go_logic import BLACK, EMPTY, WHITE, Game, GoError

RECORDS_FILE = "records.txt"
SAVE_VERSION = 1


def load_records(path=RECORDS_FILE):
    records = []
    if not os.path.exists(path):
        return records
    with open(path, encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split(";")
            if len(parts) != 4:
                continue
            try:
                records.append((parts[0], int(parts[1]), float(parts[2]), parts[3]))
            except ValueError:
                continue
    return records


def save_record(path, name, size, diff):
    name = name.replace(";", ",")
    now = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
    with open(path, "a", encoding="utf-8") as f:
        f.write(name + ";" + str(size) + ";" + str(diff) + ";" + now + "\n")


def top_records(records, count=10):
    ordered = sorted(records, key=lambda r: r[2], reverse=True)
    return ordered[:count]


def save_log(game, folder="."):
    if len(game.log) == 0:
        return None
    now = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    path = os.path.join(folder, "log_" + now + ".txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write("Партия Го, поле " + str(game.size) + "x" + str(game.size) + "\n")
        for line in game.log:
            f.write(line + "\n")
    return path


def save_game(path, game, mode="hot", record_saved=False):
    data = {
        "version": SAVE_VERSION,
        "size": game.size,
        "names": [game.names[BLACK], game.names[WHITE]],
        "handicap": game.handicap,
        "handicap_color": game.handicap_color,
        "time_limit": game.time_limit,
        "mode": mode,
        "record_saved": record_saved,
        "state": game.snapshot(),
        "past": game.past,
        "future": game.future,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def validate_state(state, size, time_limit):
    def valid_board(board):
        return (isinstance(board, list) and len(board) == size
                and all(isinstance(row, list) and len(row) == size
                        and all(type(stone) is int and stone in (EMPTY, BLACK, WHITE) for stone in row)
                        for row in board))

    def nonnegative_int(value):
        return type(value) is int and value >= 0

    if not isinstance(state, dict):
        return False
    remaining = state["remaining"]
    turn = state["turn"]
    timeout = state["timed_out"]
    passes = state["passes"]
    finished = state["finished"]
    captured = state["captured"]
    log = state["log"]
    return (valid_board(state["board"])
            and (state["prev_board"] is None or valid_board(state["prev_board"]))
            and type(turn) is int and turn in (BLACK, WHITE)
            and nonnegative_int(passes) and passes <= 2
            and nonnegative_int(state["move_number"]) and passes <= state["move_number"]
            and isinstance(captured, list) and len(captured) == 2 and all(map(nonnegative_int, captured))
            and isinstance(log, list) and all(isinstance(line, str) for line in log)
            and type(finished) is bool and finished == (passes == 2 or timeout is not None)
            and (timeout is None or (type(timeout) is int and timeout == turn and passes < 2 and time_limit > 0))
            and (remaining is None if not time_limit else
                 isinstance(remaining, list) and len(remaining) == 2
                 and all(type(t) in (int, float) and 0 <= t <= time_limit and math.isfinite(t)
                         and (t == 0) == (color == timeout)
                         for color, t in zip((BLACK, WHITE), remaining))))


def load_game(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        names = data["names"]
        mode = data["mode"]
        record_saved = data["record_saved"]
        if (type(data["version"]) is not int or data["version"] != SAVE_VERSION
                or not isinstance(names, list) or len(names) != 2
                or not all(isinstance(name, str) for name in names)
                or mode not in ("hot", *LEVELS) or type(record_saved) is not bool):
            raise ValueError
        game = Game(data["size"], *names, handicap=data["handicap"],
                    handicap_color=data.get("handicap_color", BLACK), time_limit=data["time_limit"])
        past, future, state = data["past"], data["future"], data["state"]
        if (not isinstance(past, list) or not isinstance(future, list)
                or not all(validate_state(item, game.size, game.time_limit) for item in [state, *past, *future])):
            raise ValueError
        game.restore(state)
        game.past = past
        game.future = future
        return game, mode, record_saved
    except (KeyError, TypeError, ValueError, GoError, RecursionError) as error:
        raise GoError("недопустимый файл сохранения") from error
