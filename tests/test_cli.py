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

    def test_unknown_expect_key_returns_2(self):
        folder = tempfile.mkdtemp()
        spec = os.path.join(folder, "spec.json")
        rec = os.path.join(folder, "recorded.json")
        with open(spec, "w", encoding="utf-8") as handle:
            json.dump([{"name": "c", "prompt": "p", "expect": {"contians": ["x"]}}], handle)
        with open(rec, "w", encoding="utf-8") as handle:
            json.dump({"c": {"output": "x"}}, handle)
        code, _, err = self.run_cli([spec, "--recorded", rec])
        self.assertEqual(code, 2)
        self.assertIn("unknown expect key", err)

    def test_fail_on_skip_returns_1(self):
        spec, rec = self.make_files()
        code, out, _ = self.run_cli([spec, "--recorded", rec, "--fail-on-skip"])
        self.assertEqual(code, 1)
        self.assertIn("1 skipped", out)

    def test_fail_on_skip_all_recorded_returns_0(self):
        spec, rec = self.make_files()
        with open(rec, "w", encoding="utf-8") as handle:
            json.dump({"ok": {"output": "hello"}, "bad": {"output": "goodbye"},
                       "missing": {"output": "x"}}, handle)
        code, _, _ = self.run_cli([spec, "--recorded", rec, "--fail-on-skip"])
        self.assertEqual(code, 0)

    def test_recorded_not_object_returns_2(self):
        spec, _ = self.make_files()
        folder = os.path.dirname(spec)
        rec = os.path.join(folder, "list.json")
        with open(rec, "w", encoding="utf-8") as handle:
            json.dump([{"output": "x"}], handle)
        code, _, err = self.run_cli([spec, "--recorded", rec])
        self.assertEqual(code, 2)
        self.assertIn("cannot read recorded outputs", err)

    def test_recorded_invalid_json_returns_2(self):
        spec, _ = self.make_files()
        folder = os.path.dirname(spec)
        rec = os.path.join(folder, "broken.json")
        with open(rec, "w", encoding="utf-8") as handle:
            handle.write("{broken")
        code, _, err = self.run_cli([spec, "--recorded", rec])
        self.assertEqual(code, 2)
        self.assertIn("cannot read recorded outputs", err)

    def test_directory_target_prefixes_case_names(self):
        folder = tempfile.mkdtemp()
        specs = os.path.join(folder, "specs")
        os.makedirs(specs)
        with open(os.path.join(specs, "refund.json"), "w", encoding="utf-8") as handle:
            json.dump([{"name": "policy", "prompt": "p", "expect": {"contains": ["refund"]}}], handle)
        rec = os.path.join(folder, "recorded.json")
        with open(rec, "w", encoding="utf-8") as handle:
            json.dump({"refund/policy": {"output": "a refund"}}, handle)
        code, out, _ = self.run_cli([specs, "--recorded", rec])
        self.assertEqual(code, 0, out)
        self.assertIn("PASS refund/policy", out)

    def test_structured_output_is_serialized_for_json_keys(self):
        folder = tempfile.mkdtemp()
        spec = os.path.join(folder, "spec.json")
        rec = os.path.join(folder, "recorded.json")
        with open(spec, "w", encoding="utf-8") as handle:
            json.dump([{"name": "c", "prompt": "p", "expect": {"json_keys": ["answer"]}}], handle)
        with open(rec, "w", encoding="utf-8") as handle:
            json.dump({"c": {"output": {"answer": "ok"}}}, handle)
        code, out, _ = self.run_cli([spec, "--recorded", rec])
        self.assertEqual(code, 0, out)

    def test_malformed_record_is_a_failure(self):
        folder = tempfile.mkdtemp()
        spec = os.path.join(folder, "spec.json")
        rec = os.path.join(folder, "recorded.json")
        with open(spec, "w", encoding="utf-8") as handle:
            json.dump([{"name": "c", "prompt": "p", "expect": {"contains": ["x"]}}], handle)
        with open(rec, "w", encoding="utf-8") as handle:
            json.dump({"c": "just a string"}, handle)
        code, out, _ = self.run_cli([spec, "--recorded", rec])
        self.assertEqual(code, 1)
        self.assertIn("FAIL c", out)
        self.assertIn("recorded:", out)

    def test_bad_latency_is_a_failure(self):
        folder = tempfile.mkdtemp()
        spec = os.path.join(folder, "spec.json")
        rec = os.path.join(folder, "recorded.json")
        with open(spec, "w", encoding="utf-8") as handle:
            json.dump([{"name": "c", "prompt": "p", "expect": {"contains": ["x"]}}], handle)
        with open(rec, "w", encoding="utf-8") as handle:
            json.dump({"c": {"output": "x", "latency_ms": "fast"}}, handle)
        code, out, _ = self.run_cli([spec, "--recorded", rec])
        self.assertEqual(code, 1)
        self.assertIn("latency_ms must be a number", out)

    def test_missing_output_field_uses_empty_string(self):
        folder = tempfile.mkdtemp()
        spec = os.path.join(folder, "spec.json")
        rec = os.path.join(folder, "recorded.json")
        with open(spec, "w", encoding="utf-8") as handle:
            json.dump([{"name": "c", "prompt": "p", "expect": {"not_contains": ["bad"]}}], handle)
        with open(rec, "w", encoding="utf-8") as handle:
            json.dump({"c": {"latency_ms": 10}}, handle)
        code, out, _ = self.run_cli([spec, "--recorded", rec])
        self.assertEqual(code, 0, out)

    def test_version_flag(self):
        out = io.StringIO()
        with redirect_stdout(out):
            with self.assertRaises(SystemExit) as ctx:
                main(["--version"])
        self.assertEqual(ctx.exception.code, 0)
        self.assertIn("prompt-spec 0.3.0", out.getvalue())


if __name__ == "__main__":
    unittest.main()
