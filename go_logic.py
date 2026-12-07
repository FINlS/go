EMPTY = 0
BLACK = 1
WHITE = 2
KOMI = 6.5
SIZES = (9, 13, 19)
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


def count_score(board):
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
    score[WHITE] += KOMI
    return score


def coord_name(size, x, y):
    return LETTERS[x] + str(size - y)


class Game:
    def __init__(self, size, black_name="Игрок 1", white_name="Игрок 2"):
        if size not in SIZES:
            raise GoError("недопустимый размер поля: " + str(size))
        self.size = size
        self.board = [[EMPTY] * size for _ in range(size)]
        self.prev_board = None
        self.turn = BLACK
        self.passes = 0
        self.captured = {BLACK: 0, WHITE: 0}
        self.names = {BLACK: black_name, WHITE: white_name}
        self.log = []
        self.move_number = 0
        self.finished = False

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
        self.prev_board = self.board
        self.passes += 1
        self.move_number += 1
        self.log.append(str(self.move_number) + ". " + self.player_label() + ": пас")
        self.turn = 3 - self.turn
        if self.passes >= 2:
            self.finished = True
            self.log.append(self.result_text())

    def score(self):
        return count_score(self.board)

    def winner(self):
        score = self.score()
        if score[BLACK] > score[WHITE]:
            winner = BLACK
        else:
            winner = WHITE
        return winner, abs(score[BLACK] - score[WHITE])

    def result_text(self):
        score = self.score()
        winner, diff = self.winner()
        text = "Чёрные: " + str(score[BLACK]) + ", белые: " + str(score[WHITE])
        text += " (с коми " + str(KOMI) + ")\n"
        text += "Победили " + COLOR_NAMES[winner] + " (" + self.names[winner] + ") с разницей " + str(diff)
        return text
