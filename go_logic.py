EMPTY = 0
BLACK = 1
WHITE = 2
KOMI = 6.5
HANDICAP_KOMI = 0.5
SIZES = (9, 13, 19)
HANDICAPS = (0, *range(2, 10))
LETTERS = "ABCDEFGHJKLMNOPQRST"
COLOR_NAMES = {BLACK: "чёрные", WHITE: "белые"}


class GoError(Exception):
    pass


def neighbors(board, x, y):
    size = len(board)
    result = []
    for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
        nx = x + dx
        ny = y + dy
        if 0 <= nx < size and 0 <= ny < size:
            result.append((nx, ny))
    return result


def copy_board(board):
    return [row[:] for row in board]


def find_group(board, x, y):
    color = board[y][x]
    group = [(x, y)]
    liberties = set()
    i = 0
    while i < len(group):
        gx, gy = group[i]
        i += 1
        for nx, ny in neighbors(board, gx, gy):
            if board[ny][nx] == EMPTY:
                liberties.add((nx, ny))
            elif board[ny][nx] == color and (nx, ny) not in group:
                group.append((nx, ny))
    return group, liberties


def apply_move(board, x, y, color):
    new_board = copy_board(board)
    new_board[y][x] = color
    enemy = 3 - color
    count = 0
    for nx, ny in neighbors(new_board, x, y):
        if new_board[ny][nx] == enemy:
            group, liberties = find_group(new_board, nx, ny)
            if len(liberties) == 0:
                for gx, gy in group:
                    new_board[gy][gx] = EMPTY
                count += len(group)
    group, liberties = find_group(new_board, x, y)
    if len(liberties) == 0:
        return None
    return new_board, count


def count_score(board, komi=KOMI, komi_color=WHITE):
    size = len(board)
    score = {BLACK: 0, WHITE: 0}
    visited = set()
    for y in range(size):
        for x in range(size):
            if board[y][x] != EMPTY:
                score[board[y][x]] += 1
            elif (x, y) not in visited:
                area = [(x, y)]
                visited.add((x, y))
                borders = set()
                i = 0
                while i < len(area):
                    ax, ay = area[i]
                    i += 1
                    for nx, ny in neighbors(board, ax, ay):
                        if board[ny][nx] == EMPTY:
                            if (nx, ny) not in visited:
                                visited.add((nx, ny))
                                area.append((nx, ny))
                        else:
                            borders.add(board[ny][nx])
                if len(borders) == 1:
                    score[borders.pop()] += len(area)
    score[komi_color] += komi
    return score


def coord_name(size, x, y):
    return LETTERS[x] + str(size - y)


def handicap_points(size, count):
    if count == 0:
        return []
    lo = 2 if size == 9 else 3
    hi = size - 1 - lo
    mid = size // 2
    points = [(hi, lo), (lo, hi), (hi, hi), (lo, lo)]
    if count <= 4:
        return points[:count]
    if count >= 6:
        points += [(lo, mid), (hi, mid)]
    if count >= 8:
        points += [(mid, lo), (mid, hi)]
    if count % 2:
        points.append((mid, mid))
    return points


class Game:
    def __init__(self, size, black_name="Игрок 1", white_name="Игрок 2", *,
                 handicap=0, handicap_color=BLACK, time_limit=0, history=True):
        if type(size) is not int or size not in SIZES:
            raise GoError("недопустимый размер поля: " + str(size))
        if type(handicap) is not int or handicap not in HANDICAPS:
            raise GoError("фора должна быть 0 или от 2 до 9 камней")
        if type(handicap_color) is not int or handicap_color not in (BLACK, WHITE):
            raise GoError("неизвестный цвет форы")
        if type(time_limit) is not int or not 0 <= time_limit <= 86400:
            raise GoError("недопустимый лимит времени")
        self.size = size
        self.handicap = handicap
        self.handicap_color = handicap_color
        self.time_limit = time_limit
        self.komi = HANDICAP_KOMI if handicap else KOMI
        self.komi_color = 3 - handicap_color if handicap else WHITE
        self.board = [[EMPTY] * size for _ in range(size)]
        for x, y in handicap_points(size, handicap):
            self.board[y][x] = handicap_color
        self.prev_board = None
        self.turn = 3 - handicap_color if handicap else BLACK
        self.passes = 0
        self.captured = {BLACK: 0, WHITE: 0}
        self.names = {BLACK: black_name, WHITE: white_name}
        self.log = []
        self.move_number = 0
        self.finished = False
        self.timed_out = None
        self.remaining = {BLACK: time_limit, WHITE: time_limit} if time_limit else None
        self.keep_history = history
        self.past = []
        self.future = []

    def snapshot(self):
        return {
            "board": copy_board(self.board),
            "prev_board": None if self.prev_board is None else copy_board(self.prev_board),
            "turn": self.turn,
            "passes": self.passes,
            "captured": [self.captured[BLACK], self.captured[WHITE]],
            "log": self.log[:],
            "move_number": self.move_number,
            "finished": self.finished,
            "timed_out": self.timed_out,
            "remaining": None if self.remaining is None else [self.remaining[BLACK], self.remaining[WHITE]],
        }

    def restore(self, state):
        self.board = copy_board(state["board"])
        prev = state["prev_board"]
        self.prev_board = None if prev is None else copy_board(prev)
        self.turn = state["turn"]
        self.passes = state["passes"]
        self.captured = dict(zip((BLACK, WHITE), state["captured"]))
        self.log = state["log"][:]
        self.move_number = state["move_number"]
        self.finished = state["finished"]
        self.timed_out = state["timed_out"]
        remaining = state["remaining"]
        self.remaining = None if remaining is None else dict(zip((BLACK, WHITE), remaining))

    def remember_action(self):
        if self.keep_history:
            self.past.append(self.snapshot())
            self.future.clear()

    def undo(self):
        if not self.past:
            return False
        self.future.append(self.snapshot())
        self.restore(self.past.pop())
        return True

    def redo(self):
        if not self.future:
            return False
        self.past.append(self.snapshot())
        self.restore(self.future.pop())
        return True

    def elapse(self, seconds):
        """Списывает время у текущего игрока; True означает проигрыш по времени."""
        if self.finished or self.remaining is None or seconds <= 0:
            return False
        if seconds < self.remaining[self.turn]:
            self.remaining[self.turn] -= seconds
            return False
        self.remember_action()
        self.remaining[self.turn] = 0
        self.timed_out = self.turn
        self.finished = True
        self.log.append(self.result_text())
        return True

    def check_move(self, x, y, color):
        if not (0 <= x < self.size and 0 <= y < self.size):
            return None, "клетка вне поля"
        if self.board[y][x] != EMPTY:
            return None, "клетка занята"
        result = apply_move(self.board, x, y, color)
        if result is None:
            return None, "самоубийство запрещено"
        if result[0] == self.prev_board:
            return None, "правило ко"
        return result, ""

    def legal_moves(self):
        moves = []
        for y in range(self.size):
            for x in range(self.size):
                result, reason = self.check_move(x, y, self.turn)
                if result is not None:
                    moves.append((x, y))
        return moves

    def player_label(self):
        return self.names[self.turn] + " (" + COLOR_NAMES[self.turn] + ")"

    def play(self, x, y):
        if self.finished:
            raise GoError("игра уже окончена")
        result, reason = self.check_move(x, y, self.turn)
        if result is None:
            raise GoError(reason)
        self.remember_action()
        new_board, count = result
        self.prev_board = self.board
        self.board = new_board
        self.captured[self.turn] += count
        self.passes = 0
        self.move_number += 1
        text = str(self.move_number) + ". " + self.player_label() + ": " + coord_name(self.size, x, y)
        if count > 0:
            text += ", взято камней: " + str(count)
        self.log.append(text)
        self.turn = 3 - self.turn
        return count

    def pass_turn(self):
        if self.finished:
            raise GoError("игра уже окончена")
        self.remember_action()
        self.prev_board = self.board
        self.passes += 1
        self.move_number += 1
        self.log.append(str(self.move_number) + ". " + self.player_label() + ": пас")
        self.turn = 3 - self.turn
        if self.passes >= 2:
            self.finished = True
            self.log.append(self.result_text())

    def score(self):
        return count_score(self.board, self.komi, self.komi_color)

    def winner(self):
        if self.timed_out is not None:
            return 3 - self.timed_out, None
        score = self.score()
        if score[BLACK] > score[WHITE]:
            winner = BLACK
        else:
            winner = WHITE
        return winner, abs(score[BLACK] - score[WHITE])

    def result_text(self):
        winner, diff = self.winner()
        if self.timed_out is not None:
            return "Время истекло: " + self.player_label() + ". Победили " + COLOR_NAMES[winner] + " (" + self.names[winner] + ")."
        score = self.score()
        text = "Чёрные: " + str(score[BLACK]) + ", белые: " + str(score[WHITE])
        text += f" (коми {self.komi}: {COLOR_NAMES[self.komi_color]})\n"
        text += "Победили " + COLOR_NAMES[winner] + " (" + self.names[winner] + ") с разницей " + str(diff)
        return text
