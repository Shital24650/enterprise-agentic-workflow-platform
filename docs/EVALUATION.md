# Evaluation and test strategy

## Golden dataset

`app.evaluation.golden_dataset.GOLDEN_CASES` contains 20 synthetic labeled queries. Each case identifies the expected tool and one relevant fixture ID.

## Metrics

- **Tool selection accuracy** = correctly selected tools / total examples.
- **Task completion rate** = requests that finish with status `completed` and contain the labeled evidence source / total examples.
- **Agent failure rate** = requests ending in `failed`, `tool_error`, or `invalid` / total examples.
- **Retrieval precision** = relevant retrieved IDs / all retrieved IDs.
- **Retrieval recall** = relevant retrieved IDs / all expected relevant IDs.

The metrics are calculated by executable code. Values must be generated from a test/evaluation run; this document intentionally does not publish unexecuted scores.

## Run

```bash
pytest -q
python -c "from app.evaluation.agent import evaluate_agent; from app.evaluation.golden_dataset import GOLDEN_CASES; print(evaluate_agent(GOLDEN_CASES))"
```

The evaluation dataset uses only fictional fixtures and deterministic routing. It is a reproducible demonstration, not a statistically representative enterprise benchmark.
