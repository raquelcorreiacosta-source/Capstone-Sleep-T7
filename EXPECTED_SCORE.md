# Expected hold-out score — Team T7, Sleep-EDF

Registered before the hold-out data was downloaded (`tracks/HOLDOUT_EVALUATION.md`, step 2).

## Expected score

| | Cohen's κ (default metric) |
|---|---|
| **Whole nights — mean ± SD across the 10 folds** | **0.832 ± 0.027** (range 0.796–0.883) |
| Whole nights — mean ± SD across the 68 subjects | 0.831 ± 0.071 (range 0.605–0.941) |
| Sleep period ± 30 min (papers' window) — across folds | 0.762 ± 0.040 (range 0.701–0.831) |
| Sleep period ± 30 min — across subjects | 0.751 ± 0.084 |

The hold-out is scored on whole nights, so the first row is our estimate. A hold-out κ within or a little below
that range is what we expect.

## Why scores above the human ceiling are not a leak

The usual human ceiling is κ ≈ 0.76. Our whole-night estimate (0.832) is above it, and so are some cut-night
scores: the young subjects average κ 0.810 on cut nights, and 35 of the 68 subjects are above 0.76. We checked why
this is not leakage:

- **Whole nights are easier than the ceiling suggests.** About 69 % of a whole night is Wake, which is easy to
  recognise, so κ on whole nights is higher than κ on the sleep period. On the papers' window (sleep ± 30 min) the
  mean is 0.751, below 0.76.
- **Split by subject.** Both nights of a subject are always in the same fold, so the model never sees the test
  person during training.
- **Nothing learns from the test fold.** The RF and the network are fit on the training side only. The network's
  early-stopping subjects are taken from the training side, and each night is scaled with its own median and IQR,
  without labels.
- **Young, healthy subjects are easier.** Their sleep stages are clearer than the older subjects' (cut nights:
  young 0.810, older 0.730). And 0.76 is an average agreement across scorers and datasets, not a hard limit for
  any single subject.

## How it was estimated

- **Split unit:** subject (both nights of a subject always in the same fold).
- **Folds:** 10-fold `GroupKFold` by subject over the 68 Sleep-Cassette training subjects (133 nights); the 10
  hold-out subjects were never downloaded into the training folder (`assert_no_holdout`).
- **Training rows:** sleep period ± 30 min of each training night, minus epochs flagged by the integrity check.
  **Test rows:** every epoch of the test nights (whole nights), plus the ± 30 min window for comparison.
- Source: `notebooks/track_sleep_edf_cnn.ipynb`, section 11 (RESULTS.md row 28).

## Frozen final model

- **Commit:** `1b16906` (the hold-out is predicted by section 12 of `notebooks/track_sleep_edf_cnn.ipynb` at
  this commit, without changes).
- **Model:** average of the class probabilities of two models, P = 0.5 · P_RF + 0.5 · P_CNN:
  - **RF** — random forest (200 trees, class-weighted) on 42 hand-made features, refit on all 68 subjects;
  - **CNN + BiLSTM** — the 10 fold networks saved by the cross-validation run
    (`notebooks/cnn_lstm_models/notebook/fold0–9.pt`), their probabilities averaged.
- Preprocessing: 0.3–30 Hz band-pass on EEG and EOG; for the network, each channel scaled with its night's median
  and IQR. Seed 0.
