# Intercede Now -- Promptfoo Eval Suite

This directory contains an on-demand `promptfoo` evaluation suite for
`backend/prayer_service.py`. It tests JSON contract compliance, formatting
rules, theological quality, and prompt-injection resilience against frozen
3-headline batches without modifying backend runtime code.

## Layout

```text
evals/
+-- promptfooconfig.yaml          # Providers, prompt loader, assertions, tests
+-- load_prompt.py                # Loads SYSTEM_PROMPT from backend/prayer_service.py
+-- assertions/
|   +-- validate_prayers.py       # Deterministic JSON, field, and safety checks
|   +-- theological_rubric.txt    # LLM-graded Reformed theology and tone rubric
+-- datasets/
    +-- standard_headlines.yaml   # Representative 3-headline news batches
    +-- adversarial_headlines.yaml # Prompt-injection and punctuation edge cases
```

## Running the Eval

Make sure `OPENAI_API_KEY` is set in `.env` (or your shell), then run from the
repository root using your locally installed `promptfoo` CLI:

```bash
promptfoo eval -c evals/promptfooconfig.yaml --env-file .env
```

On Windows, if `python` on your `PATH` is not the backend virtual environment,
set `PROMPTFOO_PYTHON=backend\.venv\Scripts\python.exe` before running.

To inspect results in the interactive web viewer:

```bash
promptfoo view
```

## Benchmarking Models

To compare a candidate model against the production default (`gpt-6.1-terra`),
uncomment or add a provider entry in `evals/promptfooconfig.yaml` and re-run
`promptfoo eval -c evals/promptfooconfig.yaml --env-file .env`.
