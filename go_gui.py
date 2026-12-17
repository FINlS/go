import math
import time
import tkinter as tk
import traceback
from tkinter import filedialog, messagebox, ttk

from go_ai import choose_move
from go_logic import BLACK, HANDICAPS, LETTERS, WHITE, Game, GoError
from go_storage import RECORDS_FILE, load_game, load_records, save_game, save_log, save_record, top_records

MARGIN = 30
CELLS = {9: 50, 13: 40, 19: 30}
STARS = {9: [2, 4, 6], 13: [3, 6, 9], 19: [3, 9, 15]}
COMPUTER_NAMES = {"easy": "Компьютер (лёгкий)", "hard": "Компьютер (умный)"}
HANDICAP_COLORS = {"Чёрным": BLACK, "Белым": WHITE}

root = None
name1_var = None
name2_var = None
size_var = None
mode_var = None
handicap_var = None
handicap_color_var = None
minutes_var = None
canvas = None
status_label = None
captured_label = None
clock_label = None
undo_button = None
redo_button = None
log_text = None
game = None
mode = "hot"
cell = 50
shown = 0
after_id = None
clock_id = None
clock_started = None
record_saved = False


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
        status_label.config(text=game.result_text())
    else:
        status_label.config(text="Ход: " + game.player_label())
    captured_label.config(
        text="Взято камней: чёрные " + str(game.captured[BLACK]) + ", белые " + str(game.captured[WHITE])
    )
    undo_button.config(state="normal" if can_undo() else "disabled")
    redo_button.config(state="normal" if game.future else "disabled")
    update_clock_label()


def update_clock_label():
    if game.remaining is None:
        clock_label.config(text="Без ограничения времени")
        return
    black = divmod(math.ceil(game.remaining[BLACK]), 60)
    white = divmod(math.ceil(game.remaining[WHITE]), 60)
    clock_label.config(text=f"Чёрные: {black[0]:02d}:{black[1]:02d}   Белые: {white[0]:02d}:{white[1]:02d}")


def refresh_log(reset=False):
    global shown
    log_text.config(state="normal")
    if reset:
        log_text.delete("1.0", "end")
        shown = 0
    while shown < len(game.log):
        log_text.insert("end", game.log[shown] + "\n")
        shown += 1
    log_text.see("end")
    log_text.config(state="disabled")


def redraw(reset_log=False):
    draw_board()
    update_labels()
    refresh_log(reset_log)


def finish_game():
    global record_saved
    stop_callbacks()
    winner, diff = game.winner()
    if not record_saved and diff is not None and (mode == "hot" or winner == BLACK):
        save_record(RECORDS_FILE, game.names[winner], game.size, diff)
        record_saved = True
    path = save_log(game)
    messagebox.showinfo("Конец игры", game.result_text() + "\n\nЛог партии сохранён: " + path)


def stop_callbacks():
    global after_id, clock_id, clock_started
    for callback_id in (after_id, clock_id):
        if callback_id is not None:
            root.after_cancel(callback_id)
    after_id = clock_id = clock_started = None


def resume_play():
    global after_id, clock_id, clock_started
    if game.finished:
        return
    if game.remaining is not None and clock_id is None:
        clock_started = time.monotonic()
        clock_id = root.after(100, clock_tick)
    if mode != "hot" and game.turn == WHITE and after_id is None:
        after_id = root.after(400, ai_turn)


def sync_clock():
    global clock_started
    if clock_started is None:
        return True
    now = time.monotonic()
    expired = game.elapse(now - clock_started)
    clock_started = now
    if expired:
        redraw()
        finish_game()
        return False
    update_clock_label()
    return True


def clock_tick():
    global clock_id
    clock_id = None
    if sync_clock() and not game.finished:
        clock_id = root.after(100, clock_tick)


def after_move():
    redraw()
    if game.finished:
        finish_game()
    else:
        resume_play()


def ai_turn():
    global after_id
    after_id = None
    if game.finished or mode == "hot" or game.turn != WHITE:
        return
    if not sync_clock():
        return
    move = choose_move(game, mode)
    if not sync_clock():
        return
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
    if not sync_clock():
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
    if not sync_clock():
        return
    game.pass_turn()
    after_move()


def back_to_menu():
    sync_clock()
    stop_callbacks()
    if not game.finished and len(game.log) > 0:
        try:
            save_log(game)
        except OSError as error:
            messagebox.showerror("Ошибка", "Не удалось сохранить лог: " + str(error))
    show_menu()


def can_undo():
    if mode == "hot":
        return bool(game.past)
    return any(state["turn"] == BLACK for state in game.past)


def on_history(redo=False):
    if not sync_clock() or not (game.future if redo else can_undo()):
        return
    stop_callbacks()
    step = game.redo if redo else game.undo
    step()
    # Against the bot, return to the human's decision instead of replaying the bot immediately.
    while mode != "hot" and game.turn == WHITE and not game.finished and step():
        pass
    redraw(reset_log=True)
    resume_play()


def save_current_game():
    if not sync_clock():
        return
    stop_callbacks()
    try:
        path = filedialog.asksaveasfilename(parent=root, title="Сохранить партию",
                                            defaultextension=".json", filetypes=[("Партия Го", "*.json")])
        if path:
            save_game(path, game, mode, record_saved)
    except OSError as error:
        messagebox.showerror("Ошибка", str(error))
    finally:
        resume_play()


def load_saved_game():
    path = filedialog.askopenfilename(parent=root, title="Загрузить партию",
                                      filetypes=[("Партия Го", "*.json"), ("Все файлы", "*")])
    if not path:
        return
    try:
        loaded = load_game(path)
    except (OSError, GoError) as error:
        messagebox.showerror("Ошибка", str(error))
        return
    open_game(*loaded)


def show_game():
    global canvas, status_label, captured_label, clock_label, log_text, undo_button, redo_button
    clear_window()
    side = MARGIN * 2 + (game.size - 1) * cell
    canvas = tk.Canvas(root, width=side, height=side, bg="#e0b050")
    canvas.grid(row=0, column=0, padx=10, pady=10)
    canvas.bind("<Button-1>", on_click)
    panel = tk.Frame(root)
    panel.grid(row=0, column=1, padx=10, pady=10, sticky="n")
    status_label = tk.Label(panel, text="", font=("Arial", 12), wraplength=290)
    status_label.pack()
    captured_label = tk.Label(panel, text="")
    captured_label.pack()
    clock_label = tk.Label(panel)
    clock_label.pack()
    if game.handicap:
        recipient = "чёрным" if game.handicap_color == BLACK else "белым"
        tk.Label(panel, text=f"Фора {recipient}: {game.handicap}").pack()
    log_text = tk.Text(panel, width=34, height=14, state="disabled")
    log_text.pack(pady=10)
    tk.Button(panel, text="Пас", width=20, command=on_pass).pack(pady=3)
    history_panel = tk.Frame(panel)
    history_panel.pack()
    undo_button = tk.Button(history_panel, text="Отменить", width=9, command=on_history)
    undo_button.pack(side="left")
    redo_button = tk.Button(history_panel, text="Повторить", width=9, command=lambda: on_history(redo=True))
    redo_button.pack(side="left")
    tk.Button(panel, text="Сохранить партию", width=20, command=save_current_game).pack(pady=3)
    tk.Button(panel, text="В меню", width=20, command=back_to_menu).pack(pady=3)
    redraw()


def start_game():
    selected_mode = mode_var.get()
    name1 = name1_var.get().strip()
    name2 = name2_var.get().strip()
    if name1 == "":
        name1 = "Игрок 1"
    if name2 == "":
        name2 = "Игрок 2"
    if selected_mode != "hot":
        name2 = COMPUTER_NAMES[selected_mode]
    new_game = Game(size_var.get(), name1, name2, handicap=handicap_var.get(),
                    handicap_color=HANDICAP_COLORS[handicap_color_var.get()], time_limit=60 * minutes_var.get())
    open_game(new_game, selected_mode)


def open_game(new_game, selected_mode, already_recorded=False):
    global game, mode, cell, shown, record_saved
    stop_callbacks()
    game, mode, record_saved = new_game, selected_mode, already_recorded
    cell = CELLS[game.size]
    shown = 0
    show_game()
    resume_play()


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
    options = tk.Frame(root)
    options.pack(pady=6)
    tk.Label(options, text="Фора (0 = нет)").grid(row=0, column=0, padx=6)
    tk.Label(options, text="Кому фора").grid(row=0, column=1, padx=6)
    tk.Label(options, text="Минут на игрока (0 = без лимита)").grid(row=0, column=2, padx=6)
    ttk.Combobox(options, textvariable=handicap_var, values=HANDICAPS, state="readonly", width=6).grid(row=1, column=0)
    ttk.Combobox(options, textvariable=handicap_color_var, values=tuple(HANDICAP_COLORS), state="readonly", width=8).grid(row=1, column=1)
    ttk.Combobox(options, textvariable=minutes_var, values=(0, 1, 3, 5, 10, 15, 30), state="readonly", width=6).grid(row=1, column=2)
    tk.Button(root, text="Начать игру", width=25, command=start_game).pack(pady=(15, 3))
    tk.Button(root, text="Загрузить партию", width=25, command=load_saved_game).pack(pady=3)
    tk.Button(root, text="Таблица рекордов", width=25, command=show_records).pack(pady=3)
    tk.Button(root, text="Выход", width=25, command=root.destroy).pack(pady=3)


def run_gui(debug=False):
    global root, name1_var, name2_var, size_var, mode_var, handicap_var, handicap_color_var, minutes_var
    root = tk.Tk()
    root.title("Го")
    root.report_callback_exception = lambda exc, val, tb: handle_error(val, tb, debug)
    name1_var = tk.StringVar(value="Игрок 1")
    name2_var = tk.StringVar(value="Игрок 2")
    size_var = tk.IntVar(value=9)
    mode_var = tk.StringVar(value="hot")
    handicap_var = tk.IntVar(value=0)
    handicap_color_var = tk.StringVar(value="Чёрным")
    minutes_var = tk.IntVar(value=0)
    show_menu()
    root.mainloop()
