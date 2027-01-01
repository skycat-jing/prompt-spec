import unittest

from prompt_spec.runner import (
    CaseResult,
    RunResult,
    load_recorded,
    output_text,
    parse_latency,
    render_json,
    render_text,
    run_cases,
)
from prompt_spec.spec import Case


class OutputTextTests(unittest.TestCase):
    def test_string_is_unchanged(self):
        self.assertEqual(output_text("hello"), "hello")

    def test_dict_is_serialized_as_json(self):
        self.assertEqual(output_text({"answer": "네"}), '{"answer": "네"}')

    def test_list_is_serialized_as_json(self):
        self.assertEqual(output_text(["a", "b"]), '["a", "b"]')

    def test_none_becomes_empty_string(self):
        self.assertEqual(output_text(None), "")

    def test_other_scalars_become_strings(self):
        self.assertEqual(output_text(42), "42")
        self.assertEqual(output_text(True), "True")


class ParseLatencyTests(unittest.TestCase):
    def test_missing_latency_is_zero(self):
        self.assertEqual(parse_latency(None), (0.0, None))

    def test_number_and_numeric_string(self):
        self.assertEqual(parse_latency(1800), (1800.0, None))
        self.assertEqual(parse_latency("900"), (900.0, None))

    def test_bool_is_reported(self):
        latency, problem = parse_latency(True)
        self.assertEqual(latency, 0.0)
        self.assertIn("must be a number", problem)

    def test_bad_string_is_reported(self):
        _, problem = parse_latency("fast")
        self.assertIn("must be a number", problem)

    def test_negative_is_reported(self):
        _, problem = parse_latency(-5)
        self.assertIn("negative", problem)


class RunCasesTests(unittest.TestCase):
    def test_missing_record_is_skipped(self):
        run = run_cases([Case(name="c", prompt="p")], {})
        self.assertEqual(run.skipped, 1)
        self.assertTrue(run.results[0].skipped)
        self.assertTrue(run.ok())

    def test_null_record_is_skipped(self):
        run = run_cases([Case(name="c", prompt="p")], {"c": None})
        self.assertEqual(run.failed, 0)
        self.assertEqual(run.skipped, 1)

    def test_record_of_wrong_type_is_a_failure(self):
        run = run_cases([Case(name="c", prompt="p")], {"c": ["not", "an", "object"]})
        self.assertEqual(run.failed, 1)
        self.assertEqual(run.results[0].failures[0].check, "recorded")

    def test_structured_output_runs_text_checks(self):
        cases = [Case(name="c", prompt="p", expect={"contains": ["answer"], "json_keys": ["answer"]})]
        run = run_cases(cases, {"c": {"output": {"answer": "ok"}}})
        self.assertEqual(run.passed, 1)

    def test_fail_on_skip_changes_ok(self):
        run = RunResult([CaseResult("c", passed=False, skipped=True, note="no recorded output")])
        self.assertTrue(run.ok())
        self.assertFalse(run.ok(fail_on_skip=True))

    def test_failures_keep_ok_false_with_fail_on_skip(self):
        run = RunResult([CaseResult("c", passed=False)])
        self.assertFalse(run.ok(fail_on_skip=True))


class RenderTests(unittest.TestCase):
    def test_render_text_lists_failures_and_summary(self):
        run = RunResult([
            CaseResult("a", passed=True),
            CaseResult("b", passed=False),
            CaseResult("c", passed=False, skipped=True, note="no recorded output"),
        ])
        text = render_text(run)
        self.assertIn("PASS a", text)
        self.assertIn("FAIL b", text)
        self.assertIn("SKIP c (no recorded output)", text)
        self.assertIn("1 passed, 1 failed, 1 skipped", text)

    def test_render_json_statuses(self):
        import json

        run = RunResult([
            CaseResult("a", passed=True),
            CaseResult("c", passed=False, skipped=True, note="no recorded output"),
        ])
        data = json.loads(render_json(run))
        self.assertEqual([case["status"] for case in data["cases"]], ["pass", "skip"])

    def test_load_recorded_none_returns_empty(self):
        self.assertEqual(load_recorded(None), {})

    def test_load_recorded_rejects_non_object(self):
        import json
        import os
        import tempfile

        path = os.path.join(tempfile.mkdtemp(), "r.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(["x"], handle)
        with self.assertRaises(ValueError):
            load_recorded(path)


if __name__ == "__main__":
    unittest.main()
