# Notebook 05 code package

1. Extract this entire folder. Keep `data/`, `reports/` and `manifest.json` beside the notebook.
2. Install dependencies in your notebook environment: `python -m pip install -r requirements.txt`.
3. Open `05_injury_severity_submission.ipynb` and run from the top.
4. `RUN_ROBUSTNESS=True` reruns the fixed 30 diagnostic fits. False loads saved diagnostic outputs for quick review.
5. Presentation plots are exported into `figures/`. Distinguish original final-test plots from exploratory comparisons.

Original final predictions are retained, and their metrics are checked against the saved results. To reproduce the original frozen fit itself, run `python reproduce_frozen_evaluation.py` from this folder. It writes to `reports/notebook05/core/reproduced_final_test/`, preserves the original snapshots and compares numeric predictions. For exact reproduction use Python 3.12 and `requirements-reproducible.txt`. That replays an already-viewed evaluation; it is not a fresh test. The earlier research notebook is in `archive/` and documents the historical experiments; it is not the recommended Run All entry point.

The notebook handles reported-injury severity, not accident occurrence or annual counts. Do not present event-detail results as prediction before an accident. No final-test thresholds or settings were changed for the new diagnostics.
