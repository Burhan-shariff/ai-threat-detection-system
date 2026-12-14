# Datasets

- `sample_events.csv`: 200 synthetic rows for demos and tests (upload this in the app).
- `sample_events_with_errors.csv`: same idea, with deliberately bad rows to test rejection.

## Training data (Milestone 4)

The model trains on **synthetic** data from `ml/generate_data.py` (seed 42, 6,000 rows,
12% suspicious). Nothing is downloaded and no real traffic is used.

- Label: 0 = normal, 1 = suspicious (brute force, scan/flood, or large transfer).
- Class imbalance: about 88% normal, handled with `class_weight="balanced"`.
- Deliberate overlap: benign backups, busy hosts and mistyped passwords look a bit
  like attacks; some attacks are low-and-slow. This produces realistic mistakes.
- Limitations: the generator is written by us, so the model partly learns our own
  patterns. High scores here show the pipeline works, not real-world accuracy.
  To go further, map a public dataset (e.g. NSL-KDD) to these columns and cite its
  source and license here.
