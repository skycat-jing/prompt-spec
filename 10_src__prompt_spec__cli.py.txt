"""Command line entry point for prompt-spec."""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from . import __version__
from .runner import load_recorded, render_json, render_text, run_cases
from .spec import SpecError, load_cases, load_dir


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="prompt-spec",
        description="Regression tests for LLM prompts, run against recorded outputs.",
    )
    parser.add_argument("target", help="A spec .json file or a directory of them")
    parser.add_argument("--recorded", required=True,
                        help="JSON file of recorded outputs keyed by case name")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        import os
        cases = load_dir(args.target) if os.path.isdir(args.target) else load_cases(args.target)
    except SpecError as exc:
        print(f"prompt-spec: {exc}", file=sys.stderr)
        return 2
    try:
        recorded = load_recorded(args.recorded)
    except (OSError, ValueError) as exc:
        print(f"prompt-spec: cannot read recorded outputs: {exc}", file=sys.stderr)
        return 2
    run = run_cases(cases, recorded)
    sys.stdout.write(render_json(run) + "\n" if args.format == "json" else render_text(run))
    return 0 if run.ok() else 1


if __name__ == "__main__":
    sys.exit(main())
