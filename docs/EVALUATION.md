# Evaluation and test strategy

## Tool-selection golden dataset

`app.evaluation.golden_dataset.GOLDEN_CASES` contains 20 synthetic labeled queries. Each case identifies the expected local tool and relevant fixture ID. `evaluate_agent` measures:

- **Tool selection accuracy** = correctly selected tools / total examples.
- **Task completion rate** = requests that finish with status `completed` and contain the labeled evidence source / total examples.
- **Agent failure rate** = requests ending in `failed`, `tool_error`, or `invalid` / total examples.

The CI regression test runs all 20 cases and asserts the deterministic fixture baseline.

## RAG retrieval evaluation

`evaluate_retriever` accepts a retriever callable and labeled query/source pairs. The Chroma-to-LangGraph integration suite ingests three synthetic documents and evaluates three labeled queries using a deterministic token-hash vectorizer. It asserts 1.0 precision and 1.0 recall on that controlled fixture set. This is a functional regression test, not evidence that a production embedding model achieves those scores.

- **Retrieval precision** = relevant retrieved IDs / all retrieved IDs.
- **Retrieval recall** = relevant retrieved IDs / all expected relevant IDs.

## Reproduce

```bash
ruff check .
pytest -ra --cov=app --cov-report=term-missing
python -c "from app.evaluation.agent import evaluate_agent; from app.evaluation.golden_dataset import GOLDEN_CASES; print(evaluate_agent(GOLDEN_CASES))"
```

The evaluation uses fictional fixtures and deterministic routing. The 20-case dataset is small and is not statistically representative of enterprise traffic. Review false positives, false negatives, source attribution and relevance threshold behavior before extending it.
