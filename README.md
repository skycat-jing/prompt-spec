# prompt-spec

> Lightweight regression testing and evaluation framework for LLMs and agent prompts.

prompt-spec is an open-source testing utility designed to catch prompt regressions, validate output schemas, and benchmark latency across model updates.

## Key Features
- Deterministic Assertions: Test JSON schemas, regex constraints, and keyword inclusions in LLM outputs.
- Regression Guard: Track cost, latency, and response consistency across prompt revisions.
- CI/CD Ready: Seamlessly integrates into GitHub Actions with zero external server dependencies.

## Quick Start
```bash
pip install prompt-spec
prompt-spec run tests/prompts/
```

## License
MIT License
