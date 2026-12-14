import io
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

from main import main, parse_args


def run_main(argv):
    out = io.StringIO()
    with redirect_stdout(out):
        code = main(argv)
    return code, out.getvalue()


class TestMain(unittest.TestCase):
    def test_parse_defaults(self):
        args = parse_args([])
        self.assertIsNone(args.batch)
        self.assertEqual(args.size, 9)
        self.assertEqual(args.black, "easy")
        self.assertEqual(args.white, "hard")
        self.assertFalse(args.debug)

    def test_batch_mode(self):
        code, text = run_main(["--batch", "2", "--size", "9"])
        self.assertEqual(code, 0)
        self.assertIn("партий: 2", text)

    def test_batch_wrong_count_prints_error_without_traceback(self):
        code, text = run_main(["--batch", "0"])
        self.assertEqual(code, 1)
        self.assertIn("Ошибка", text)
        self.assertNotIn("Traceback", text)

    def test_debug_mode_raises(self):
        with self.assertRaises(Exception):
            run_main(["--batch", "0", "--debug"])

    def test_wrong_size_is_rejected_by_argparse(self):
        with redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                parse_args(["--size", "5"])

    def test_help(self):
        with redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(SystemExit):
                parse_args(["--help"])
        self.assertIn("--batch", out.getvalue())

    def test_gui_is_started_without_batch(self):
        calls = []
        fake_gui = SimpleNamespace(run_gui=lambda debug: calls.append(debug))
        with patch.dict(sys.modules, {"go_gui": fake_gui}):
            code, text = run_main([])
        self.assertEqual(code, 0)
        self.assertEqual(calls, [False])

    def test_missing_tkinter_prints_message(self):
        with patch.dict(sys.modules, {"tkinter": None}):
            sys.modules.pop("go_gui", None)
            code, text = run_main([])
        self.assertEqual(code, 1)
        self.assertIn("tkinter", text)
        self.assertNotIn("Traceback", text)

    def test_missing_tkinter_in_debug_mode_raises(self):
        with patch.dict(sys.modules, {"tkinter": None}):
            sys.modules.pop("go_gui", None)
            with self.assertRaisesRegex(ModuleNotFoundError, "tkinter"):
                run_main(["--debug"])


if __name__ == "__main__":
    unittest.main()
