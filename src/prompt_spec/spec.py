"""Load prompt test cases from a JSON file.

A spec file is a list of cases:

    [
      {
        "name": "refund question",
        "prompt": "How do I get a refund?",
        "expect": {
          "contains": ["refund"],
          "regex": ["\\d+ days"],
          "json_keys": ["answer"],
          "max_latency_ms": 2000
        }
      }
    ]

Cases without "expect" are loaded as smoke cases.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List


class SpecError(ValueError):
    """Raised when a spec file is missing or malformed."""


@dataclass
class Case:
    name: str
    prompt: str
    expect: Dict[str, Any] = field(default_factory=dict)


def load_cases(path: str) -> List[Case]:
    if not os.path.isfile(path):
        raise SpecError(f"spec file not found: {path}")
    try:
        with open(path, "r", encoding="utf-8") as handle:
            raw = json.load(handle)
    except json.JSONDecodeError as exc:
        raise SpecError(f"invalid JSON in {path}: {exc}") from exc
    if isinstance(raw, dict):
        raw = raw.get("cases", [])
    if not isinstance(raw, list):
        raise SpecError("spec must be a list of cases or an object with 'cases'")

    cases: List[Case] = []
    seen = set()
    for index, item in enumerate(raw):
        if not isinstance(item, dict) or "name" not in item or "prompt" not in item:
            raise SpecError(f"case {index}: needs 'name' and 'prompt'")
        name = str(item["name"])
        if name in seen:
            raise SpecError(f"duplicate case name: {name}")
        seen.add(name)
        expect = item.get("expect") or {}
        if not isinstance(expect, dict):
            raise SpecError(f"case {name}: 'expect' must be an object")
        cases.append(Case(name=name, prompt=str(item["prompt"]), expect=expect))
    return cases


def load_dir(path: str) -> List[Case]:
    """Load every *.json spec file in a directory, sorted by name."""
    if not os.path.isdir(path):
        raise SpecError(f"not a directory: {path}")
    cases: List[Case] = []
    for name in sorted(os.listdir(path)):
        if name.endswith(".json"):
            for case in load_cases(os.path.join(path, name)):
                case.name = f"{name[:-5]}/{case.name}"
                cases.append(case)
    return cases
