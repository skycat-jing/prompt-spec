import unittest

from prompt_spec.assertions import evaluate


class AssertionTests(unittest.TestCase):
    def test_contains_passes_and_fails(self):
        self.assertEqual(evaluate({"contains": ["refund"]}, "a refund is possible"), [])
        failures = evaluate({"contains": ["refund"]}, "nothing here")
        self.assertEqual(failures[0].check, "contains")

    def test_contains_empty_list_passes(self):
        self.assertEqual(evaluate({"contains": []}, "anything"), [])

    def test_contains_is_case_sensitive(self):
        self.assertTrue(evaluate({"contains": ["Refund"]}, "a refund is possible"))

    def test_not_contains(self):
        self.assertEqual(evaluate({"not_contains": ["I cannot"]}, "sure"), [])
        self.assertTrue(evaluate({"not_contains": ["I cannot"]}, "I cannot do that"))

    def test_regex(self):
        self.assertEqual(evaluate({"regex": ["\\d+ days"]}, "within 14 days"), [])
        self.assertTrue(evaluate({"regex": ["\\d+ days"]}, "soon"))

    def test_bad_regex_is_a_failure_not_a_crash(self):
        failures = evaluate({"regex": ["("]}, "text")
        self.assertEqual(failures[0].check, "regex")
        self.assertIn("bad pattern", failures[0].detail)

    def test_json_keys(self):
        self.assertEqual(evaluate({"json_keys": ["answer"]}, '{"answer": "ok"}'), [])
        self.assertTrue(evaluate({"json_keys": ["answer"]}, '{"other": 1}'))
        self.assertTrue(evaluate({"json_keys": ["answer"]}, "not json"))

    def test_json_keys_rejects_non_object_json(self):
        failures = evaluate({"json_keys": ["answer"]}, '["answer"]')
        self.assertEqual(failures[0].check, "json_keys")
        self.assertIn("not an object", failures[0].detail)

    def test_latency_and_tokens(self):
        self.assertEqual(evaluate({"max_latency_ms": 1000}, "x", latency_ms=900), [])
        self.assertTrue(evaluate({"max_latency_ms": 1000}, "x", latency_ms=1500))
        self.assertEqual(evaluate({"max_tokens": 100}, "short"), [])
        self.assertTrue(evaluate({"max_tokens": 1}, "a much longer output string"))

    def test_latency_at_limit_passes(self):
        self.assertEqual(evaluate({"max_latency_ms": 1000}, "x", latency_ms=1000), [])

    def test_token_estimate_boundary(self):
        # 8 characters estimate to 2 tokens: exactly at the limit passes, one over fails.
        self.assertEqual(evaluate({"max_tokens": 2}, "abcdefgh"), [])
        self.assertTrue(evaluate({"max_tokens": 1}, "abcdefgh"))

    def test_empty_expect_passes(self):
        self.assertEqual(evaluate({}, "anything at all"), [])

    def test_multiple_failures_are_all_reported(self):
        failures = evaluate({"contains": ["a"], "not_contains": ["b"]}, "b only")
        self.assertEqual(sorted(f.check for f in failures), ["contains", "not_contains"])


if __name__ == "__main__":
    unittest.main()
