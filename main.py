import argparse
import sys

from go_ai import LEVELS
from go_batch import format_batch, run_batch
from go_logic import SIZES


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Игра Го. Без ключей открывается окно игры, с ключом --batch партии играет компьютер."
    )
    parser.add_argument("--batch", type=int, metavar="N", help="сыграть N партий компьютер против компьютера без окна")
    parser.add_argument("--size", type=int, choices=SIZES, default=9, help="размер поля для --batch (по умолчанию 9)")
    parser.add_argument("--black", choices=LEVELS, default="easy", help="уровень чёрных для --batch (по умолчанию easy)")
    parser.add_argument("--white", choices=LEVELS, default="hard", help="уровень белых для --batch (по умолчанию hard)")
    parser.add_argument("--debug", action="store_true", help="показывать Traceback при ошибках")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    try:
        if args.batch is not None:
            stats = run_batch(args.batch, args.size, args.black, args.white)
            print(format_batch(stats))
        else:
            from go_gui import run_gui

            run_gui(args.debug)
    except Exception as error:
        if args.debug:
            raise
        print("Ошибка: " + str(error))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
