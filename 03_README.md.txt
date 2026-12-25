# prompt-spec

Regression tests for LLM prompts. Describe each prompt case and what a good
output must contain, point it at a JSON file of recorded outputs, and it tells
you which cases broke. No API key and no network access needed: standard
library only, Python 3.9+.

## Spec format

```json
[
  {
    "name": "refund policy",
    "prompt": "How do I get a refund?",
    "expect": {
      "contains": ["refund"],
      "not_contains": ["I cannot"],
      "regex": ["\\d+ (days|business days)"],
      "json_keys": ["answer", "steps"],
      "max_latency_ms": 2500,
      "max_tokens": 400
    }
  }
]
```

Every key in `expect` is optional:

| Check | Passes when |
| --- | --- |
| `contains` | every string appears in the output |
| `not_contains` | none of the strings appear |
| `regex` | every pattern matches somewhere (a bad pattern is a failure, not a crash) |
| `json_keys` | the output parses as a JSON object with all listed keys |
| `max_latency_ms` | the recorded latency is at or under the limit |
| `max_tokens` | a rough character/4 token estimate is at or under the limit |

## Recorded outputs

A JSON object keyed by case name (for a directory of specs, the key is
`<file name without .json>/<case name>`):

```json
{
  "refund policy": {
    "output": "You can request a refund within 14 days of purchase.",
    "latency_ms": 1800
  }
}
```

A case with no recorded output is reported as skipped, not failed.

## Install and run

```console
$ pip install .
$ prompt-spec examples/refund.json --recorded examples/recorded.json
PASS refund policy
PASS refund json

2 passed, 0 failed, 0 skipped
```

or straight from the source tree:

```console
$ PYTHONPATH=src python3 -m prompt_spec examples/refund.json --recorded examples/recorded.json
```

Options:

| Option | Meaning |
| --- | --- |
| `--recorded FILE` | JSON file of recorded outputs (required). |
| `--format text\|json` | Human-readable report or JSON for CI. |

Exit code is 0 when every case passes, 1 when any case fails, 2 on a bad spec
file or unreadable recorded file.

## Tests

```console
$ PYTHONPATH=src python3 -m unittest discover -s tests
```

17 tests cover spec loading, each assertion, skipping, and the CLI.

## License

MIT
