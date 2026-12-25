import json
import os
import tempfile
import unittest

from prompt_spec.spec import Case, SpecError, load_cases, load_dir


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


if __name__ == "__main__":
    unittest.main()
