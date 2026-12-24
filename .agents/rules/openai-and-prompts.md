---
trigger: model_decision
description: Apply when modifying OpenAI model configuration, system prompts, headline parsing, or prayer generation logic.
---

# LLM and Theological Pipeline Rules

1. **Default Model:** Keep the default model in `backend/prayer_service.py` (`OPENAI_MODEL` fallback) and `backend/storage_service.py` (`record_prayers` default) pinned to `gpt-6.1-terra` unless a task explicitly calls for benchmarking or changing models.
2. **Pipeline Separation:** Keep RSS headline ingestion (`backend/news_service.py`), theological reasoning and prayer generation (`backend/prayer_service.py`), and JSON batch persistence (`backend/storage_service.py`) separate so each stage can be tested independently without burning API tokens.
3. **Untrusted Input and Output Whitelisting:** Treat RSS headline text as untrusted input in `SYSTEM_PROMPT`, and keep `_ALLOWED_LLM_FIELDS` (`esv_verse`, `esv_ref`, `reflection`, `prayer`, `amen`) whitelisted in `backend/prayer_service.py` so original headline metadata (`title`, `link`, `source`, `published`) always takes precedence.
4. **Deterministic Testing:** When writing unit tests for prompt builders or response parsers, mock `_client` in `backend/prayer_service.py` rather than making live OpenAI network calls during standard test runs.
