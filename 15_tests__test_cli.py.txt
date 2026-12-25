import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from prompt_spec.cli import main


class CliTests(unittest.TestCase):
    def run_cli(self, args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(args)
        return code, out.getvalue(), err.getvalue()

    def make_files(self):
        folder = tempfile.mkdtemp()
        spec = os.path.join(folder, "spec.json")
        rec = os.path.join(folder, "recorded.json")
        with open(spec, "w", encoding="utf-8") as handle:
            json.dump([
                {"name": "ok", "prompt": "p", "expect": {"contains": ["hello"]}},
                {"name": "bad", "prompt": "p", "expect": {"contains": ["goodbye"]}},
                {"name": "missing", "prompt": "p", "expect": {"contains": ["x"]}},
            ], handle)
        with open(rec, "w", encoding="utf-8") as handle:
            json.dump({"ok": {"output": "hello there"}, "bad": {"output": "hello there"}}, handle)
        return spec, rec

    def test_failures_return_1(self):
        spec, rec = self.make_files()
        code, out, _ = self.run_cli([spec, "--recorded", rec])
        self.assertEqual(code, 1)
        self.assertIn("PASS ok", out)
        self.assertIn("FAIL bad", out)
        self.assertIn("SKIP missing", out)
        self.assertIn("1 passed, 1 failed, 1 skipped", out)

    def test_json_format(self):
        spec, rec = self.make_files()
        code, out, _ = self.run_cli([spec, "--recorded", rec, "--format", "json"])
        data = json.loads(out)
        self.assertEqual(code, 1)
        self.assertEqual(data["failed"], 1)
        self.assertEqual(len(data["cases"]), 3)

    def test_all_pass_returns_0(self):
        spec, rec = self.make_files()
        folder = os.path.dirname(spec)
        with open(rec, "w", encoding="utf-8") as handle:
            json.dump({"ok": {"output": "hello"}, "bad": {"output": "goodbye"},
                       "missing": {"output": "x"}}, handle)
        code, out, _ = self.run_cli([spec, "--recorded", rec])
        self.assertEqual(code, 0)
        self.assertIn("3 passed, 0 failed", out)

    def test_bad_spec_returns_2(self):
        code, _, err = self.run_cli(["/nonexistent/spec.json", "--recorded", "/nonexistent/r.json"])
        self.assertEqual(code, 2)
        self.assertIn("prompt-spec:", err)

    def test_examples_pass(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        code, out, _ = self.run_cli([
            os.path.join(root, "examples", "refund.json"),
            "--recorded", os.path.join(root, "examples", "recorded.json"),
        ])
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
