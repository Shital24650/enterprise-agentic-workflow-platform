# Testing guide

## Install

```bash
python -m pip install -e ".[dev]"
```

## Run quality checks

```bash
ruff check .
pytest -ra --cov=app --cov-report=term-missing
```

The suite covers mock response behavior, workflow routing, retries and execution limits, MCP tool contracts and stdio discovery, RDF/SPARQL queries, FastAPI authentication/validation, RAG chunking, retrieval metrics and ChromaDB storage.

The ChromaDB integration test injects deterministic test vectors so it does not download Sentence Transformer weights. To exercise the actual local embedding model, instantiate `LocalEmbeddingFunction`; the first run may download the model files.

## CI

GitHub Actions installs the package and development extras, runs Ruff and pytest, then uploads JUnit and coverage reports. Review the Actions tab for the commit-specific result. Do not treat a pending run or a lint-only pass as a full test pass.
