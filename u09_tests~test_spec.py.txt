import json
import os
import tempfile
import unittest

from prompt_spec.spec import Case, SpecError, load_cases, load_dir, validate_expect


class SpecTests(unittest.TestCase):
    def write(self, name, data):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, name)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(data, handle)
        return path

    def test_load_list(self):
        path = self.write("a.json", [{"name": "c1", "prompt": "hi"}])
        cases = load_cases(path)
        self.assertEqual(len(cases), 1)
        self.assertEqual(cases[0].name, "c1")
        self.assertEqual(cases[0].expect, {})

    def test_load_object_with_cases(self):
        path = self.write("a.json", {"cases": [{"name": "c1", "prompt": "hi", "expect": {"contains": ["x"]}}]})
        cases = load_cases(path)
        self.assertEqual(cases[0].expect["contains"], ["x"])

    def test_duplicate_name_is_error(self):
        path = self.write("a.json", [{"name": "c1", "prompt": "a"}, {"name": "c1", "prompt": "b"}])
        with self.assertRaises(SpecError):
            load_cases(path)

    def test_missing_field_is_error(self):
        path = self.write("a.json", [{"name": "c1"}])
        with self.assertRaises(SpecError):
            load_cases(path)

    def test_missing_file_is_error(self):
        with self.assertRaises(SpecError):
            load_cases("/nonexistent/spec.json")

    def test_load_dir_prefixes_names(self):
        folder = tempfile.mkdtemp()
        with open(os.path.join(folder, "one.json"), "w", encoding="utf-8") as handle:
            json.dump([{"name": "c1", "prompt": "a"}], handle)
        cases = load_dir(folder)
        self.assertEqual(cases[0].name, "one/c1")

    def test_unknown_expect_key_is_error(self):
        path = self.write("a.json", [{"name": "c1", "prompt": "hi", "expect": {"contians": ["x"]}}])
        with self.assertRaises(SpecError) as ctx:
            load_cases(path)
        self.assertIn("unknown expect key", str(ctx.exception))
        self.assertIn("contians", str(ctx.exception))

    def test_unknown_expect_key_message_lists_known_keys(self):
        with self.assertRaises(SpecError) as ctx:
            validate_expect("c1", {"contians": ["x"]})
        self.assertIn("contains", str(ctx.exception))

    def test_expect_list_check_must_be_list_of_strings(self):
        with self.assertRaises(SpecError):
            validate_expect("c1", {"contains": "refund"})
        with self.assertRaises(SpecError):
            validate_expect("c1", {"regex": [123]})

    def test_max_latency_must_be_non_negative_number(self):
        validate_expect("c1", {"max_latency_ms": 2500})
        validate_expect("c1", {"max_latency_ms": 12.5})
        for bad in ("2500", True, -1, None):
            with self.assertRaises(SpecError):
                validate_expect("c1", {"max_latency_ms": bad})

    def test_max_tokens_must_be_non_negative_int(self):
        validate_expect("c1", {"max_tokens": 400})
        for bad in (1.5, True, -1, "400"):
            with self.assertRaises(SpecError):
                validate_expect("c1", {"max_tokens": bad})

    def test_empty_name_is_error(self):
        path = self.write("a.json", [{"name": "  ", "prompt": "hi"}])
        with self.assertRaises(SpecError):
            load_cases(path)

    def test_prompt_must_be_string(self):
        path = self.write("a.json", [{"name": "c1", "prompt": 42}])
        with self.assertRaises(SpecError):
            load_cases(path)

    def test_expect_must_be_object(self):
        path = self.write("a.json", [{"name": "c1", "prompt": "hi", "expect": ["contains"]}])
        with self.assertRaises(SpecError):
            load_cases(path)

    def test_invalid_json_is_error(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "bad.json")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("{not json")
        with self.assertRaises(SpecError) as ctx:
            load_cases(path)
        self.assertIn("invalid JSON", str(ctx.exception))

    def test_top_level_number_is_error(self):
        path = self.write("a.json", 7)
        with self.assertRaises(SpecError):
            load_cases(path)

    def test_load_dir_no_spec_files_is_error(self):
        folder = tempfile.mkdtemp()
        with open(os.path.join(folder, "notes.txt"), "w", encoding="utf-8") as handle:
            handle.write("hi")
        with self.assertRaises(SpecError) as ctx:
            load_dir(folder)
        self.assertIn("no .json spec files", str(ctx.exception))

    def test_load_dir_ignores_non_json_files(self):
        folder = tempfile.mkdtemp()
        with open(os.path.join(folder, "one.json"), "w", encoding="utf-8") as handle:
            json.dump([{"name": "c1", "prompt": "a"}], handle)
        with open(os.path.join(folder, "recorded.json.bak"), "w", encoding="utf-8") as handle:
            handle.write("{}")
        cases = load_dir(folder)
        self.assertEqual([c.name for c in cases], ["one/c1"])

    def test_load_dir_sorted_by_file_name(self):
        folder = tempfile.mkdtemp()
        for file_name, case_name in (("b.json", "second"), ("a.json", "first")):
            with open(os.path.join(folder, file_name), "w", encoding="utf-8") as handle:
                json.dump([{"name": case_name, "prompt": "p"}], handle)
        cases = load_dir(folder)
        self.assertEqual([c.name for c in cases], ["a/first", "b/second"])

    def test_case_defaults(self):
        case = Case(name="c", prompt="p")
        self.assertEqual(case.expect, {})


if __name__ == "__main__":
    unittest.main()
