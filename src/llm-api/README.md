# OSP Campaign Atlas — LLM Coding API (`src/llm-api`)

FastAPI microservice implementing structured LLM extraction (via LiteLLM + Instructor), Eligibility Gates #1–#3 evaluation, normalized URL/Markdown source ingestion, sequential ID allocation across both verified and interim datasets, and row/dataset inter-rater reliability metrics (`Agreement Rate` & Cohen's κ).

## Configuration

All runtime settings are loaded from the root `.env` file via `app/config.py` (`get_settings()`):

- Server: `LLM_API_HOST`, `LLM_API_PORT`, `LLM_API_VERSION`, `LLM_CORS_ORIGINS`
- Model & Provider: `LLM_MODEL`, `LLM_API_KEY`, `LLM_API_BASE`, `LLM_LOCAL_API_BASE`, `LLM_EVALUATOR`
- Sampling & Hardware: `LLM_TEMPERATURE`, `LLM_GATES_TEMPERATURE`, `LLM_CODING_TEMPERATURE`, `LLM_NUM_CTX`, `LLM_NUM_GPU`, `LLM_LOW_VRAM`, `LLM_MAX_TOKENS`

## Local Run

```bash
uv run uvicorn app.main:app --app-dir src/llm-api --host 0.0.0.0 --port 5000
```

Interactive OpenAPI documentation is available at `/docs` and `/redoc`.
