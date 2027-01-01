"""Load prompt test cases from a JSON file.

A spec file is a list of cases:

    [
      {
        "name": "refund question",
        "prompt": "How do I get a refund?",
        "expect": {
          "contains": ["refund"],
          "regex": ["\\\\d+ days"],
          "json_keys": ["answer"],
          "max_latency_ms": 2000
        }
      }
    ]

Cases without "expect" are loaded as smoke cases. Unknown or malformed
expect keys are rejected when the spec is loaded, so a typo cannot turn a
check into a silent pass.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List

LIST_CHECKS = ("contains", "not_contains", "regex", "json_keys")
KNOWN_CHECKS = frozenset(LIST_CHECKS + ("max_latency_ms", "max_tokens"))


class SpecError(ValueError):
    """Raised when a spec file is missing or malformed."""


@dataclass
class Case:
    name: str
    prompt: str
    expect: Dict[str, Any] = field(default_factory=dict)


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate_expect(name: str, expect: Dict[str, Any]) -> None:
    """Check that every key in ``expect`` is a known check with a valid value."""
    unknown = sorted(set(expect) - KNOWN_CHECKS)
    if unknown:
        raise SpecError(
            f"case {name}: unknown expect key(s): {', '.join(unknown)}; "
            f"known keys: {', '.join(sorted(KNOWN_CHECKS))}"
        )
    for key in LIST_CHECKS:
        if key in expect:
            value = expect[key]
            if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
                raise SpecError(f"case {name}: '{key}' must be a list of strings")
    if "max_latency_ms" in expect:
        value = expect["max_latency_ms"]
        if not _is_number(value) or value < 0:
            raise SpecError(f"case {name}: 'max_latency_ms' must be a non-negative number")
    if "max_tokens" in expect:
        value = expect["max_tokens"]
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise SpecError(f"case {name}: 'max_tokens' must be a non-negative integer")


def load_cases(path: str) -> List[Case]:
    if not os.path.isfile(path):
        raise SpecError(f"spec file not found: {path}")
    try:
        with open(path, "r", encoding="utf-8") as handle:
            raw = json.load(handle)
    except json.JSONDecodeError as exc:
        raise SpecError(f"invalid JSON in {path}: {exc}") from exc
    except OSError as exc:
        raise SpecError(f"cannot read {path}: {exc}") from exc
    if isinstance(raw, dict):
        raw = raw.get("cases", [])
    if not isinstance(raw, list):
        raise SpecError("spec must be a list of cases or an object with 'cases'")

    cases: List[Case] = []
    seen = set()
    for index, item in enumerate(raw):
        if not isinstance(item, dict) or "name" not in item or "prompt" not in item:
            raise SpecError(f"case {index}: needs 'name' and 'prompt'")
        name = item["name"]
        if not isinstance(name, str) or not name.strip():
            raise SpecError(f"case {index}: 'name' must be a non-empty string")
        if name in seen:
            raise SpecError(f"duplicate case name: {name}")
        seen.add(name)
        prompt = item["prompt"]
        if not isinstance(prompt, str):
            raise SpecError(f"case {name}: 'prompt' must be a string")
        expect = item.get("expect") or {}
        if not isinstance(expect, dict):
            raise SpecError(f"case {name}: 'expect' must be an object")
        validate_expect(name, expect)
        cases.append(Case(name=name, prompt=prompt, expect=expect))
    return cases


def load_dir(path: str) -> List[Case]:
    """Load every *.json spec file in a directory, sorted by name."""
    if not os.path.isdir(path):
        raise SpecError(f"not a directory: {path}")
    names = [name for name in sorted(os.listdir(path)) if name.endswith(".json")]
    if not names:
        raise SpecError(f"no .json spec files in {path}")
    cases: List[Case] = []
    for name in names:
        for case in load_cases(os.path.join(path, name)):
            case.name = f"{name[:-5]}/{case.name}"
            cases.append(case)
    return cases
