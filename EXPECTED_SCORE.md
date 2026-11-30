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
