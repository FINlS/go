import tkinter as tk
import traceback
from tkinter import messagebox, ttk

from go_ai import choose_move
from go_logic import BLACK, LETTERS, WHITE, Game, GoError
from go_storage import RECORDS_FILE, load_records, save_log, save_record, top_records

MARGIN = 30
CELLS = {9: 50, 13: 40, 19: 30}
STARS = {9: [2, 4, 6], 13: [3, 6, 9], 19: [3, 9, 15]}
COMPUTER_NAMES = {"easy": "Компьютер (лёгкий)", "hard": "Компьютер (умный)"}

root = None
name1_var = None
name2_var = None
size_var = None
mode_var = None
canvas = None
status_label = None
captured_label = None
log_text = None
game = None
mode = "hot"
cell = 50
shown = 0
after_id = None


def handle_error(error, tb, debug):
    if debug:
        traceback.print_exception(type(error), error, tb)
    messagebox.showerror("Ошибка", str(error))


def clear_window():
    for widget in root.winfo_children():
        widget.destroy()


def draw_board():
    canvas.delete("all")
    size = game.size
    end = MARGIN + (size - 1) * cell
    for i in range(size):
        pos = MARGIN + i * cell
        canvas.create_line(MARGIN, pos, end, pos)
        canvas.create_line(pos, MARGIN, pos, end)
        canvas.create_text(pos, 12, text=LETTERS[i])
        canvas.create_text(12, pos, text=str(size - i))
    for sx in STARS[size]:
        for sy in STARS[size]:
            px = MARGIN + sx * cell
            py = MARGIN + sy * cell
            canvas.create_oval(px - 3, py - 3, px + 3, py + 3, fill="black")
    r = cell // 2 - 2
    for y in range(size):
        for x in range(size):
            if game.board[y][x] != 0:
                px = MARGIN + x * cell
                py = MARGIN + y * cell
                if game.board[y][x] == BLACK:
                    fill = "black"
                else:
                    fill = "white"
                canvas.create_oval(px - r, py - r, px + r, py + r, fill=fill, outline="black")


def update_labels():
    if game.finished:
        status_label.config(text="Игра окончена")
    else:
        status_label.config(text="Ход: " + game.player_label())
    captured_label.config(
        text="Взято камней: чёрные " + str(game.captured[BLACK]) + ", белые " + str(game.captured[WHITE])
    )


def refresh_log():
    global shown
    log_text.config(state="normal")
    while shown < len(game.log):
        log_text.insert("end", game.log[shown] + "\n")
        shown += 1
    log_text.see("end")
    log_text.config(state="disabled")


def redraw():
    draw_board()
    update_labels()
    refresh_log()


def finish_game():
    winner, diff = game.winner()
    if mode == "hot" or winner == BLACK:
        save_record(RECORDS_FILE, game.names[winner], game.size, diff)
    path = save_log(game)
    messagebox.showinfo("Конец игры", game.result_text() + "\n\nЛог партии сохранён: " + path)


def schedule_ai():
    global after_id
    after_id = root.after(400, ai_turn)


def after_move():
    redraw()
    if game.finished:
        finish_game()
    elif mode != "hot" and game.turn == WHITE:
        schedule_ai()


def ai_turn():
    if game.finished or mode == "hot" or game.turn != WHITE:
        return
    move = choose_move(game, mode)
    if move is None:
        game.pass_turn()
    else:
        game.play(move[0], move[1])
    after_move()


def on_click(event):
    if game.finished:
        return
    if mode != "hot" and game.turn == WHITE:
        return
    x = round((event.x - MARGIN) / cell)
    y = round((event.y - MARGIN) / cell)
    try:
        game.play(x, y)
    except GoError as error:
        status_label.config(text="Так ходить нельзя: " + str(error))
        return
    after_move()


def on_pass():
    if game.finished:
        return
    if mode != "hot" and game.turn == WHITE:
        return
    game.pass_turn()
    after_move()


def back_to_menu():
    if after_id is not None:
        root.after_cancel(after_id)
    if not game.finished and len(game.log) > 0:
        try:
            save_log(game)
        except OSError as error:
            messagebox.showerror("Ошибка", "Не удалось сохранить лог: " + str(error))
    show_menu()


def show_game():
    global canvas, status_label, captured_label, log_text
    clear_window()
    side = MARGIN * 2 + (game.size - 1) * cell
    canvas = tk.Canvas(root, width=side, height=side, bg="#e0b050")
    canvas.grid(row=0, column=0, padx=10, pady=10)
    canvas.bind("<Button-1>", on_click)
    panel = tk.Frame(root)
    panel.grid(row=0, column=1, padx=10, pady=10, sticky="n")
    status_label = tk.Label(panel, text="", font=("Arial", 12))
    status_label.pack()
    captured_label = tk.Label(panel, text="")
    captured_label.pack()
    log_text = tk.Text(panel, width=34, height=20, state="disabled")
    log_text.pack(pady=10)
    tk.Button(panel, text="Пас", width=20, command=on_pass).pack(pady=3)
    tk.Button(panel, text="В меню", width=20, command=back_to_menu).pack(pady=3)
    redraw()


def start_game():
    global game, mode, cell, shown, after_id
    mode = mode_var.get()
    name1 = name1_var.get().strip()
    name2 = name2_var.get().strip()
    if name1 == "":
        name1 = "Игрок 1"
    if name2 == "":
        name2 = "Игрок 2"
    if mode != "hot":
        name2 = COMPUTER_NAMES[mode]
    game = Game(size_var.get(), name1, name2)
    cell = CELLS[game.size]
    shown = 0
    after_id = None
    show_game()


def show_records():
    records = top_records(load_records())
    win = tk.Toplevel(root)
    win.title("Таблица рекордов")
    table = ttk.Treeview(win, columns=("place", "name", "size", "diff", "date"), show="headings", height=10)
    table.heading("place", text="№")
    table.heading("name", text="Игрок")
    table.heading("size", text="Поле")
    table.heading("diff", text="Разница очков")
    table.heading("date", text="Дата")
    table.column("place", width=40)
    table.column("name", width=150)
    table.column("size", width=70)
    table.column("diff", width=110)
    table.column("date", width=130)
    place = 1
    for r in records:
        table.insert("", "end", values=(place, r[0], str(r[1]) + "x" + str(r[1]), r[2], r[3]))
        place += 1
    table.pack(padx=10, pady=10)


def show_menu():
    clear_window()
    tk.Label(root, text="Го", font=("Arial", 28)).pack(pady=10)
    tk.Label(root, text="Имя игрока (чёрные):").pack()
    tk.Entry(root, textvariable=name1_var).pack()
    tk.Label(root, text="Имя второго игрока (белые, для hot seat):").pack()
    tk.Entry(root, textvariable=name2_var).pack()
    tk.Label(root, text="Размер поля:").pack(pady=(10, 0))
    for s in (9, 13, 19):
        tk.Radiobutton(root, text=str(s) + "x" + str(s), variable=size_var, value=s).pack()
    tk.Label(root, text="Режим игры:").pack(pady=(10, 0))
    tk.Radiobutton(root, text="Hot seat (двое за одним компьютером)", variable=mode_var, value="hot").pack()
    tk.Radiobutton(root, text="Против компьютера (лёгкий)", variable=mode_var, value="easy").pack()
    tk.Radiobutton(root, text="Против компьютера (умный)", variable=mode_var, value="hard").pack()
    tk.Button(root, text="Начать игру", width=25, command=start_game).pack(pady=(15, 3))
    tk.Button(root, text="Таблица рекордов", width=25, command=show_records).pack(pady=3)
    tk.Button(root, text="Выход", width=25, command=root.destroy).pack(pady=3)


def run_gui(debug=False):
    global root, name1_var, name2_var, size_var, mode_var
    root = tk.Tk()
    root.title("Го")
    root.report_callback_exception = lambda exc, val, tb: handle_error(val, tb, debug)
    name1_var = tk.StringVar(value="Игрок 1")
    name2_var = tk.StringVar(value="Игрок 2")
    size_var = tk.IntVar(value=9)
    mode_var = tk.StringVar(value="hot")
    show_menu()
    root.mainloop()
