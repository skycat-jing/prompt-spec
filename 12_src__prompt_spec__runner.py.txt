"""Run prompt cases against recorded outputs and build a report."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .assertions import Failure, evaluate
from .spec import Case


@dataclass
class CaseResult:
    name: str
    passed: bool
    failures: List[Failure] = field(default_factory=list)
    skipped: bool = False
    note: str = ""


@dataclass
class RunResult:
    results: List[CaseResult] = field(default_factory=list)

    @property
    def passed(self) -> int:
        return sum(1 for r in self.results if r.passed and not r.skipped)

    @property
    def failed(self) -> int:
        return sum(1 for r in self.results if not r.passed and not r.skipped)

    @property
    def skipped(self) -> int:
        return sum(1 for r in self.results if r.skipped)

    def ok(self) -> bool:
        return self.failed == 0


def load_recorded(path: Optional[str]) -> Dict[str, Dict[str, Any]]:
    """Recorded outputs: {"case name": {"output": "...", "latency_ms": 0}}."""
    if not path:
        return {}
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    with open(path, "r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("recorded outputs must be an object keyed by case name")
    return data


def run_cases(cases: List[Case], recorded: Dict[str, Dict[str, Any]]) -> RunResult:
    run = RunResult()
    for case in cases:
        record = recorded.get(case.name)
        if record is None:
            run.results.append(CaseResult(case.name, passed=False, skipped=True,
                                          note="no recorded output"))
            continue
        output = record.get("output", "")
        latency = float(record.get("latency_ms", 0) or 0)
        failures = evaluate(case.expect, output, latency)
        run.results.append(CaseResult(case.name, passed=not failures, failures=failures))
    return run


def render_text(run: RunResult) -> str:
    lines: List[str] = []
    for result in run.results:
        if result.skipped:
            lines.append(f"SKIP {result.name} ({result.note})")
        elif result.passed:
            lines.append(f"PASS {result.name}")
        else:
            lines.append(f"FAIL {result.name}")
            for failure in result.failures:
                lines.append(f"  - {failure.check}: {failure.detail}")
    lines.append("")
    lines.append(f"{run.passed} passed, {run.failed} failed, {run.skipped} skipped")
    return "\n".join(lines) + "\n"


def render_json(run: RunResult) -> str:
    payload = {
        "passed": run.passed,
        "failed": run.failed,
        "skipped": run.skipped,
        "cases": [
            {
                "name": r.name,
                "status": "skip" if r.skipped else ("pass" if r.passed else "fail"),
                "failures": [{"check": f.check, "detail": f.detail} for f in r.failures],
            }
            for r in run.results
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)
