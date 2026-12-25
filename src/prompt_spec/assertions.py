"""Assertions that run against a recorded model output."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass
class Failure:
    check: str
    detail: str


def check_contains(text: str, needles: List[str]) -> List[Failure]:
    return [
        Failure("contains", f"missing {needle!r}")
        for needle in needles
        if needle not in text
    ]


def check_regex(text: str, patterns: List[str]) -> List[Failure]:
    failures: List[Failure] = []
    for pattern in patterns:
        try:
            if not re.search(pattern, text):
                failures.append(Failure("regex", f"no match for /{pattern}/"))
        except re.error as exc:
            failures.append(Failure("regex", f"bad pattern /{pattern}/: {exc}"))
    return failures


def check_json_keys(text: str, keys: List[str]) -> List[Failure]:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        return [Failure("json_keys", f"output is not JSON: {exc}")]
    if not isinstance(data, dict):
        return [Failure("json_keys", "JSON output is not an object")]
    return [Failure("json_keys", f"missing key {key!r}") for key in keys if key not in data]


def check_max_latency(latency_ms: float, limit: float) -> List[Failure]:
    if latency_ms > limit:
        return [Failure("max_latency_ms", f"{latency_ms:.0f}ms > {limit:.0f}ms")]
    return []


def check_max_tokens(text: str, limit: int) -> List[Failure]:
    estimate = max(1, (len(text) + 3) // 4)
    if estimate > limit:
        return [Failure("max_tokens", f"~{estimate} tokens > {limit}")]
    return []


def check_not_contains(text: str, needles: List[str]) -> List[Failure]:
    return [
        Failure("not_contains", f"found forbidden text {needle!r}")
        for needle in needles
        if needle in text
    ]


def evaluate(case_expect: Dict[str, Any], output: str, latency_ms: float = 0.0) -> List[Failure]:
    failures: List[Failure] = []
    if "contains" in case_expect:
        failures += check_contains(output, list(case_expect["contains"]))
    if "not_contains" in case_expect:
        failures += check_not_contains(output, list(case_expect["not_contains"]))
    if "regex" in case_expect:
        failures += check_regex(output, list(case_expect["regex"]))
    if "json_keys" in case_expect:
        failures += check_json_keys(output, list(case_expect["json_keys"]))
    if "max_latency_ms" in case_expect:
        failures += check_max_latency(latency_ms, float(case_expect["max_latency_ms"]))
    if "max_tokens" in case_expect:
        failures += check_max_tokens(output, int(case_expect["max_tokens"]))
    return failures
