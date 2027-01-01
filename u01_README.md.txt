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

The spec is validated when it is loaded, so a typo cannot turn a check into a
silent pass:

- an unknown key in `expect` (for example `contians`) is an error that names
  the known keys
- `contains`, `not_contains`, `regex` and `json_keys` must be lists of strings
- `max_latency_ms` must be a non-negative number, `max_tokens` a non-negative
  integer
- `name` must be a non-empty string, `prompt` a string, and names must be
  unique within a file

A spec file is either a list of cases or an object with a `cases` list. Pass a
directory to load every `*.json` file in it, sorted by file name; case names
are prefixed with the file name (`refund/policy`).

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

`output` is usually a string. A JSON object or array (a structured model
response) is serialized to JSON text first, so `json_keys` and the text checks
work on it too. A record that is not an object, or a `latency_ms` that is not
a number, is reported as a `recorded` failure instead of crashing the run. A
case with no recorded output is reported as skipped, not failed.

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
| `--fail-on-skip` | Exit 1 when any case has no recorded output, so a missing recording cannot pass CI silently. |

Exit code is 0 when every case passes, 1 when any case fails (or is skipped
with `--fail-on-skip`), 2 on a bad spec file or unreadable recorded file.

## Tests

```console
$ PYTHONPATH=src python3 -m unittest discover -s tests
```

69 tests cover spec loading and validation, each assertion, structured and
malformed recorded outputs, skipping, and the CLI.

## License

MIT
