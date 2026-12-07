import datetime
import os

RECORDS_FILE = "records.txt"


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
