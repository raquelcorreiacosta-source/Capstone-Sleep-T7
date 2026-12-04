# Results log — Sleep EDF,  Team 7

**Track:** `sleep_edf` · **Split unit:** `subject` · **Primary metric:** `Cohen's κ` ·
**Evaluation mode(s):** `new-subject`

## Iteration log

Summary of every step, in the order it was run. κ = mean Cohen's κ per subject (sd, range).
**Full** = 36 subjects, 10-fold GroupKFold; **young** = 18 subjects, LOSO; seed 0.
Rows 2–10 are on whole nights, rows 11 onwards on cropped nights (30 min of Wake kept before and after sleep), so the two blocks are not directly comparable.
Details, pre-registered predictions and per-stage recall are in the detailed logs below.
Rows 23 onwards use 68 subjects and are not comparable with rows 2–22.

| # | Date | What changed & why (one line) | Primary metric **with spread** (full · young) | Better than previous? | If not — why it was kept | Commit |
|---|---|---|---|---|---|---|
| 1 | 2026-10-07 | Supplied baseline on real Sleep-EDF; default preprocessing and features (Rafa) | 0.723 (sd 0.115, range 0.596–0.822, **3 subjects**) | — (baseline) | first run; too few subjects to compare with the rows below | `3c7e071` |
| 2 | 2026-10-28 | Same baseline on the full cohort and the young subset, the reference for rows 3–10 (Raquel) | full 0.747 (sd 0.108, 0.488–0.894) · young 0.811 (sd 0.096, 0.468–0.896) | — (reference) | — | `7cb8b50` |
| 3 | 2026-10-28 | Spectral estimator for the 5 EEG band powers: multitaper / periodogram / AR(16) instead of Welch (Raquel) | full 0.748 / 0.747 / 0.749 · young 0.811 / 0.813 / 0.814 | no (all within ±0.003) | not kept: no measurable difference, within the spread; reverted to **Welch** as the simplest | `7cb8b50` |
| 4 | 2026-10-28 | + 3 spindle features (11–16 Hz Hilbert envelope), spindles mark N2 (Raquel) | full 0.755 (sd 0.103, 0.510–0.892) · young 0.812 (sd 0.102, 0.441–0.894) | no (weak: young 9/18 improved; N2 recall unchanged) | not kept alone: tested again together with context in row 7 | `7cb8b50` |
| 5 | 2026-10-28 | Per-night normalisation (median/IQR) to remove amplitude differences between people (Raquel) | full 0.706 (sd 0.125, 0.304–0.905) · young 0.757 (sd 0.111, 0.527–0.920) | **no** (N3 recall 0.68 → 0.45) | not kept: lower κ and N3 recall, reverted (re-tested on cut nights in row 13) | `7cb8b50` |
| 6 | 2026-10-29 | + previous/next epoch features (context), as scorers look at neighbours (Raquel) | full 0.762 (sd 0.115, 0.505–0.916) · young 0.824 (sd 0.111, 0.431–0.925) | yes (31/36, 16/18 improved; N1 recall up) | — | `c4fa852` |
| 7 | 2026-10-29 | Spindle + context together (Raquel) | full **0.773** (sd 0.109, 0.506–0.916) · young **0.830** (sd 0.112, 0.420–0.920) | yes (+0.026, 34/36 · +0.020, 17/18) | **kept** — worst young subject fell (SC411 0.468 → 0.420) | `c4fa852` |
| 8 | 2026-11-13 | Preprocessing S1: EEG band-pass 0.3–30 Hz (Francesca) | full 0.752 (sd 0.104, 0.505–0.895) · young 0.809 (sd 0.080, 0.558–0.897) | no (no measurable difference) | not kept alone: S2 (row 9) contains it | `a87ba9e` |
| 9 | 2026-11-13 | Preprocessing S2: S1 + same band-pass on the EOG (Francesca) | full 0.761 (sd 0.094, 0.528–0.896) · young 0.819 (sd 0.059, 0.695–0.901) | small, not significant (p = 0.29 / 0.37) | **kept** — never worse, worst subject rose (SC411 0.484 → 0.732) | `a87ba9e` |
| 10 | 2026-11-13 | Preprocessing S3: wavelet denoising (db4) (Francesca) | full 0.716 (sd 0.125, 0.443–0.885) · young 0.769 (sd 0.133, 0.332–0.884) | **no** (N2 recall 0.82 → 0.78) | not kept: lower κ and N2 recall, reverted | `a87ba9e` |
| 11 | 2026-11-05 | **Night cut**: keep 30 min of Wake before/after sleep; whole nights are 69 % Wake, which inflates κ (Rafa) | full 0.647 (sd 0.118, 0.351–0.819) · young 0.716 (sd 0.114, 0.347–0.823) | lower, **on purpose** | **kept** — removes easy Wake (69 % → 28 %); numbers now below the human ceiling (κ ≈ 0.76), so realistic | `bd0c5a4` |
| 12 | 2026-11-06 | Night Cut + spindle + context: does the feature gain survive without the easy Wake? (Raquel) | full 0.681 (sd 0.126, 0.369–0.852) · young 0.751 (sd 0.125, 0.325–0.854) | yes (+0.035, 34/36 · +0.035, 17/18) | **kept** | `af276e1` |
| 13 | 2026-11-06 | Night Cut + per-night normalisation: **re-test of row 5**, was Wake the cause? (Raquel) | full 0.634 (sd 0.108, 0.377–0.813) · young 0.690 (sd 0.107, 0.423–0.838) | no (loss halved: −0.041 → −0.013) | not kept: still below row 12; the Wake explanation was only partly right | `af276e1` |
| 14 | 2026-11-14 | Night Cut + preprocessing S2 (Francesca) | full 0.658 (sd 0.110, 0.417-0.825) · young 0.717 (sd 0.094, 0.479-0.827)| no on average (+0.011, 18/36, p = 0.24 · +0.001, 7/18, p = 0.39) | **kept** — raises the worst subject SC411 (full 0.351 → 0.495, young 0.347 → 0.479); neutral for the others | `2b3a05e` |
| 15 | 2026-11-15 | **Full pipeline**:Night cut + preprocessing S2 + spindle + context (Rafa) | full 0.692 (sd 0.118, range 0.412-0.849 · young 0.763 (sd 0.093, range 0.530-0.851)| yes vs row 12 (young 0.751 → 0.763) | reference - puts together  everything that was implemented and tested up to this point| `bb3730d` |
| 16 | 2026-11-15 | Cut-trained model scored on cropped vs whole nights, 5 subjects: SC413 , SC414, SC423, SC441, SC 467 (Rafa) | night cut : 0.707 , whole recording: 0.807  | — (check, not a change) | — (check only; nothing changed in the pipeline) | `bb3730d` (notebook cell "5 left-out subjects twice, cropped vs whole recordings") |
| 17 | 2026-11-20 | **RF full pipeline + feature selection (filter, ANOVA)**: ANOVA F-test keeps the best 21 of 42 features, refit inside each training fold; same features, folds and balanced RF as row 15 (Rafa) | full 0.640 (sd 0.110, 0.438–0.811) · young 0.743 (sd 0.107, 0.502–0.855) | **no** (−0.052, 6/36 improved · −0.020, 3/18); full: REM recall 0.70 → 0.59, REM → N2 0.17 → 0.29 | not kept — on mixed young + older training data ANOVA drops `spindle_count` (+ prev/next), the main N2-vs-REM cue for young subjects: in the full run young −0.079 (18/18 worse) vs older −0.025 (12/18) | `813038e` |
| 18 | 2026-11-20 | **RF full pipeline + feature selection (embedded, tree importance)**: random-forest importance keeps the 21 of 42 features above the median, refit inside each training fold; same set-up as row 17 (Rafa) | full 0.665 (sd 0.118, 0.462–0.837) · young 0.746 (sd 0.101, 0.479–0.852) | **no** (−0.026, 7/36 improved · −0.018, 4/18); half of ANOVA's loss on full, same on young; REM → N2 0.17 → 0.19 | not kept — no gain over all 42 features; worst subject rose on full (SC470 0.412 → 0.462) but fell on young (SC411 0.530 → 0.479) | `813038e` |
| 19 | 2026-11-21 | **Full pipeline + gradient boosting instead of RF**: sklearn `HistGradientBoostingClassifier` (learning rate 0.1, 100 rounds, 31 leaves, min 20 per leaf, early stopping off, seed 0); same 42 features and folds as row 15, no selection. Ran first with `class_weight="balanced"` (as the RF), then with `class_weight=None` (chosen after seeing the balanced result) (Rafa) | balanced: full 0.675 (sd 0.125, 0.373–0.850) · young 0.746 — None: full 0.694 (sd 0.117, 0.397–0.844) · young 0.759 (sd 0.085, 0.514–0.844) | **no** — κ: no measurable difference (None vs row 15: +0.002, sd 0.018, 20/36, p = 0.53 · −0.004, sd 0.029, 5/18, p = 0.15); balanced lower (full 0.692 → 0.675). Balanced accuracy higher with None (+0.018, 31/36, p < 0.001 · +0.014, 15/18, p = 0.004); N1 recall 0.25 → 0.33 · 0.28 → 0.36 | not kept: κ within the spread of row 15; RF kept (same κ, already the reference) | `a7ed2a0` (results) · `db3b6b0` (code) |
| 20 | 2026-11-21 | **Age-matched models instead of one mixed model**: RF trained and tested only within each age group (young-only LOSO = row 15 young; new older-only LOSO, 18 subjects), compared per subject with the mixed full run of row 15 (folds differ: LOSO vs 10-fold) (Rafa) | older-only 0.612 (sd 0.077, 0.442–0.764) · young-only 0.763 (sd 0.093, 0.530–0.851) | **no** — older: mixed 0.630 → 0.612, −0.018 (sd 0.039), 4/18 improved, p = 0.024 · young: 0.753 → 0.763, +0.010 (sd 0.031), 9/18, p = 0.58 | not kept: one mixed model kept; with older-only training N3 recall is 0.55 (44 % predicted as N2) and REM 0.55 | `a7ed2a0` |
| 21 | 2026-11-23 | **Row 15 + HMM smoothing after the RF**: transition matrix counted on the training nights of each fold only, Viterbi on the RF probabilities of each test night; also a 3-epoch majority vote as a non-learned reference. Same folds; seeds 0, 1, 2 on full (seed noise), seed 0 on young. Scored on cut test nights, whole test nights and the sleep ±30 min window (Raquel) | cut: full 0.685 (sd 0.128, 0.391–0.856) · young 0.762 (sd 0.090, 0.517–0.872) — whole nights: full 0.787 vs RF 0.776 · young 0.855 vs 0.835 — window: full 0.684 vs 0.690 | **no** on cut and window (−0.007, 15/36 · −0.002, 7/18); whole nights +0.011 (18/36, p = 0.19) · +0.020 (13/18, p = 0.018); **N1 recall 0.25 → 0.13**, macro-F1 0.702 → 0.675. Majority vote: ±0.002 everywhere. **Seed noise of the RF: 0.692 / 0.692 / 0.693** | not kept: the gain only comes from Wake outside the sleep period and halves N1 recall (short N1 runs are "corrected" to N2/W) | `c7c74b4` |
| 22 | 2026-11-23 | **1-D CNN on the raw signals instead of features + RF**: EEG, EOG, EMG of t−1, t, t+1 (3 × 9000 samples), S2 band-pass, per-night median/IQR scaling; 4 conv blocks, ~87 000 weights; class-weighted loss (balanced, as the RF); 8 passes, Adam lr 1e-3, batch 256, no early stopping, no tuning, seed 0; same 10 folds as row 15 (full only) (Raquel) | cut: full 0.685 (sd 0.092, 0.508–0.865) — whole nights: 0.772 (sd 0.093, 0.542–0.904) vs RF 0.776 | **no** — κ: no measurable difference (−0.006, 16/36, p = 0.57 · whole −0.004, 14/36, p = 0.48). Different errors — recall CNN vs RF: N1 0.66 vs 0.25, N3 0.91 vs 0.74, REM 0.87 vs 0.70, N2 0.65 vs 0.86; macro-F1 0.733 vs 0.702; worst subject 0.508 vs 0.414 | not kept: κ (primary metric) unchanged, within the spread; adds a PyTorch dependency outside the lock file; kept as the compared alternative with a different trade-off (minority stages vs N2) | `c7c74b4` |
| 23 | 2026-11-24 | **Full pipeline (RF, row 15 set-up) on all 68 training subjects**: downloaded the remaining 32 Sleep-Cassette subjects (hold-out excluded) → 18 young + 50 older; same features, balanced RF, 10-fold GroupKFold by subject, seed 0 (Rafa) | full 68: 0.663 (sd 0.119, 0.394–0.863) · within it: young 18 0.746 · older (previous 18) 0.650 · older (new 32) 0.623 | **new reference** — not comparable with rows 2–22 (population now ~¾ older; 18 × 0.75 + 50 × 0.63 ≈ 0.663). Same 36 subjects as row 15: 0.692 → 0.698, +0.007 (sd 0.037), 17/36 improved, p = 0.52; older +0.020 (11/18, p = 0.08) · young −0.007 (6/18, p = 0.21) | kept as the reference for the 68-subject set; more training subjects gave RF no measurable gain overall | `dec4d0b` |
| 24 | 2026-11-24 | **1-D CNN of row 22 on all 68 training subjects instead of 36**: network, inputs and training unchanged (EEG, EOG, EMG of t−1, t, t+1, S2 band-pass, per-night median/IQR scaling; 4 conv blocks, ~87 000 weights; balanced class weights; 8 passes, Adam lr 1e-3, batch 256, no early stopping, seed 0); same 68 subjects and 10 folds as row 23, compared per subject with the RF of row 23 (`run_cnn_all_subjects.py`) (Rafa) | cut: full 68 0.662 (sd 0.107, 0.359–0.865) — whole nights: 0.760 (sd 0.088, 0.515–0.915) | **no** — vs RF (row 23): −0.001, 30/68 better, p = 0.74 · young −0.022, older +0.007. Recall CNN vs RF: W 0.84 vs 0.91, N1 0.67 vs 0.22, N2 0.65 vs 0.86, N3 0.90 vs 0.72, REM 0.82 vs 0.63; macro-F1 0.719 vs 0.680; worst subject 0.359 vs 0.394 | not kept: κ (primary metric) unchanged, within the spread; adds a PyTorch dependency outside the lock file; different trade-off, as in row 22 (minority stages vs N2) | `796e033` |
| 25 | 2026-11-25 | **CNN + BiLSTM sequence model instead of the 1-D CNN of row 24**: each 30-s epoch through the same 4 conv blocks on its own (64 numbers per epoch), then a bidirectional LSTM (128 units) over sequences of 20 epochs (10 min); class weights sqrt(1/frequency) instead of 1/frequency; up to 15 passes with early stopping on 3 subjects taken from the training side of each fold (patience 3); Adam lr 1e-3, weight decay 1e-4, batch 16 sequences, seed 0; same data, scaling and 10 folds as rows 23–24 (`run_cnn_lstm_all_subjects.py`). **Three things changed at once** (sequence model, class weights, early stopping) (Rafa) | cut: full 68 0.715 (sd 0.097, 0.463–0.896) — whole nights: 0.804 (sd 0.083, 0.507–0.916) | **yes** — vs RF (row 23): +0.053, 44/68 better, p = 0.00012 · young +0.003, older +0.071. vs CNN (row 24): +0.054, 56/68, p = 1e-06 · whole nights +0.044, 56/68, p = 4.6e-07. Recall vs RF: W 0.90 vs 0.91, N1 0.52 vs 0.22, N2 0.78 vs 0.86, N3 0.80 vs 0.72, REM 0.83 vs 0.63; macro-F1 0.748 vs 0.680; worst subject 0.463 vs 0.394 | kept: best result so far | `4005e0d` |
| 26 | 2026-11-26 | Automated data integrity check (Francesca) | cut: full 68 0.715 (sd 0.097, 0.463–0.896) — whole nights: 0.804 (sd 0.083, 0.507–0.916) | No - the nights we trained on were intact and had no broken epoch, so nothing changed | kept as a safety net: performs an automated check at the start of each run and removes whole nights / individual epochs (from training fold only) if broken | `2e0434a` |
| 27 | 2026-11-29 | **Whole-night score of the final RF (row 23)**: same model, 10 folds, seed and training mask (trained on the cut training nights); every epoch of the **whole** test nights scored, as the hold-out is, and the same predictions scored inside the sleep ± 30 min window (`notebooks/track_sleep_edf.ipynb`, section 8) (Raquel) | whole nights: **0.758** (sd 0.107, 0.508–0.932, 68 subjects), accuracy 0.884, macro-F1 0.694 · window: 0.658 (sd 0.125, 0.376–0.876) · cut: 0.663 (sd 0.119, 0.398–0.862) | — (a scoring protocol, not a change) | the +0.095 of whole vs cut comes only from the easy Wake outside the sleep period (window ≈ cut; W recall 0.91 → 0.97, other stages unchanged). Re-running row 23 on another machine with the pinned versions gave the same mean and sd but per-subject κ differing by up to 0.028 (range 0.398–0.862 vs 0.394–0.863 logged): environment difference to check before the final run | `f7816c3` |
| 28 | 2026-11-28 | **CNN + BiLSTM of row 25 run through the course harness** (`notebooks/track_sleep_edf_cnn.ipynb`): same model and settings, now a `fit`/`predict` model for `track.evaluate()` with `cfg={"cv_max_splits": 10, "seed": 0}`; rows = epochs of the whole nights, `train_mask` = inside the cut window + integrity mask (0 epochs flagged), so it trains on cut nights and scores whole and cut nights; folds built by `evaluate()` on whole-night rows, so the subject groupings differ from rows 23–25; the 10 fold networks are saved (`cnn_lstm_models/notebook/`, `RUN_FULL = False` reproduces the numbers without training) (Rafa) | cut: 0.724 (sd 0.088, 0.409–0.913), pooled 0.740, macro-F1 0.753 — whole nights: **0.807** (sd 0.072, 0.568–0.933), pooled 0.808. Recall (cut) W 0.91, N1 0.49, N2 0.79, N3 0.85, REM 0.84 | — (row 25 again through `evaluate()`, not a change): vs row 25 +0.009 cut (39/68, p = 0.26), +0.003 whole (38/68, p = 0.48), no measurable difference. vs RF row 23 (cut) +0.062, 51/68, p = 6.9e-06; vs RF whole nights (row 27) +0.049, 50/68, p = 1.1e-05 | kept as the reproducible version of row 25: same harness as the RF, saved fold networks | `11daa35` |
| 29 | 2026-11-29 | **RF + CNN + BiLSTM average (soft voting)** instead of the CNN + BiLSTM alone: per epoch P = 0.5 × P_RF + 0.5 × P_CNN, stage with the highest P; weight fixed in advance, plan registered before running (`0e5e157`). CNN probabilities = the out-of-fold ones of row 28; RF of row 23 (42 features, balanced, 200 trees, seed 0) re-run on **the same folds** (whole-night features, cut-window training), probabilities saved (`rf_oof_proba_cnnfolds.npz`); section 11 of the CNN notebook (Rafa) | cut: **0.751** (sd 0.084, 0.454–0.919), pooled 0.764, macro-F1 0.765 — whole nights: **0.831** (sd 0.071, 0.605–0.941), pooled 0.832. Recall (cut) W 0.93, N1 0.39, N2 0.87, N3 0.82, REM 0.83. RF alone on the same folds: cut 0.659 (sd 0.117), whole 0.761 (sd 0.103) | **yes** — vs CNN + BiLSTM alone (row 28): cut +0.027, 54/68 better, p = 2.8e-07 (young +0.044, older +0.021) · whole +0.025, 56/68, p = 7.1e-08; vs RF alone: cut +0.092, 60/68, p = 1.6e-11. N2 recall 0.79 → 0.87 (the RF's strength) while keeping most of the CNN's N3 and REM; N1 recall 0.49 → 0.39; worst subject SC461 0.409 → 0.454 | **kept — final model**, by the registered rule (higher mean κ than the CNN + BiLSTM on cut and whole nights, paired p < 0.05 on cut nights); its whole-night κ 0.831 (sd 0.071) is the number for `EXPECTED_SCORE.md` | `0e5e157` (plan) · `11daa35` (results) |
| 30 | 2026-11-30 | **Hold-out, predicted once with the frozen final model** (RF + CNN average of row 29): expected score registered first (`EXPECTED_SCORE.md`, whole nights κ 0.832 ± 0.027 across folds), then the 10 hold-out subjects (SC408 … SC480, 20 nights, 54 340 epochs) downloaded into a separate folder and every epoch of the whole recordings predicted with `write_submission()` → `predictions.csv`; RF refit on all 68 subjects (same settings and training rows as in CV), CNN = the 10 saved fold networks, probabilities averaged; no integrity filtering and no night cut at inference (the cut uses labels; every epoch must be predicted, as in the CV test folds). Scored once with `score_submission()`; section 12 of the CNN notebook (Rafa) | whole nights: **0.828** (sd 0.099, 0.563–0.913 across 10 subjects), pooled **0.825**, macro-F1 0.800, accuracy 0.913 — sleep ± 30 min: **0.769** (sd 0.100, 0.562–0.895), pooled 0.787, macro-F1 0.798. Recall (whole) W 0.97, N1 0.42, N2 0.90, N3 0.89, REM 0.86 | — (not a change: the hold-out check) — **within the registered range**: pooled 0.825 vs 0.832 ± 0.027 (fold range 0.796–0.883), 0.26 SD below the fold mean; per subject 0.828 vs 0.831 in CV (95 % CI of a 10-subject mean ≈ ± 0.07). Without SC456 the other 9 subjects: 0.857 (sd 0.036). SC456 (0.563): its second night has 4.1 h of almost flat EEG after waking (SD 0.9 µV vs 24.5 µV in Wake; electrodes off), scored W by the expert, predicted N2 (489/493 epochs); the integrity check flags only 117 of them (peak-to-peak ≈ 5.5 µV, threshold 5 µV) and acts on training only; plus an unusual N1 share (42 % / 32 % of the sleep window vs 10.5 % in CV) | reported as it is — model not changed after scoring; lessons for a next version (not applied): an inference-side rule for epochs without usable signal, an SD-based flatness threshold | `1b16906` (frozen model) · `50a4ceb` (`EXPECTED_SCORE.md`) · `e7c4037` (hold-out scoring) |



## Detailed experiment logs (evidence for the rows above)

The first blocks (preprocessing and feature rounds 1–3) use their own local numbers: S1–S3 = rows 8–10, and in the feature rounds 0 = row 2, 1–3 = row 3, 4–7 = rows 4–7, 8–10 = rows 11–13.
From the feature selection block (rows 17–18) onwards, the numbers are the rows of the iteration log.

### Planned experiments - Sprint 2, preprocessing (Francesca), registered 2026-10-31 before running
Budget: 3 switches vs the baseline, both protocols, seed 0.

| Switch | cfg | Prediction | Outcome |
|---|---|---|---|
| S1 | bandpass, eeg_band (0.3, 30) | worst subject improves; Wake recall slightly lower | worst subject improved (full 0.484 → 0.505, young 0.468 → 0.558); Wake recall unchanged (0.98) |
| S2 | S1 + filter_channels (eeg, eog) | better REM recall; N1 probably worse | REM 0.62 → 0.63, N1 0.11 → 0.13: not supported |
| S3 | wavelet db4 | N2 recall drops (spindles); K-complexes kept | N2 0.82 → 0.78: confirmed; K-complexes not tested |

### Results — preprocessing switches (iteration rows 8–10)

Whole nights (not cropped), same folds and seed as the feature rounds. 

| Experiment | Full 36 (10-fold) κ with spread | Paired (full) | Young 18 (LOSO) κ with spread | Paired (young) | Decision |
|---|---|---|---|---|---|
| baseline | 0.748 (sd 0.108, 0.484–0.899) | — | 0.810 (sd 0.096, 0.468–0.894) | — | reference |
| S1 | 0.752 (sd 0.104, 0.505–0.895) | +0.004, 16/36, p=0.91 | 0.809 (sd 0.080, 0.558–0.897) | −0.001, 5/18, p=0.08 | not kept alone |
| S2 | 0.761 (sd 0.094, 0.528–0.896) | +0.013, 17/36, p=0.29 | 0.819 (sd 0.059, 0.695–0.901) | +0.008, 6/18, p=0.37 | **kept** |
| S3 | 0.716 (sd 0.125, 0.443–0.885) |   | 0.769 (sd 0.133, 0.332–0.884) |  | rejected |

Conclusions:
- Mean κ gain of S2 is not distinguishable from zero (p = 0.29 full, 0.37 young). Kept because it
  was never worse than baseline and raised the worst subject.
- The gain is concentrated in SC411, the worst subject (full 0.484 → 0.732, young 0.468 → 0.695). The EEG filter alone gave 0.484 → 0.572 (full).
- SC411's EOG is slightly higher in amplitude than the cohort (3rd of 36 in power >30 Hz) but shows no drift or artefact. Cause of the improvement was not established.


### Planned experiments — Sprint 2 round 1, feature extraction (Raquel), registered 2026-10-28 before running

Comparison budget, fixed before any of these were run: **5 feature configurations**, each changing **one thing** against the supplied baseline (row 0, re-run on the same computer). Every one is run on both datasets with the team's CV settings: **full** = 36 subjects (18 young + 18 older), 10-fold
GroupKFold by subject; **young** = 18 subjects, leave-one-subject-out. Seed 0.
Code:
`tracks/sleep_edf_features.py` (since 2026-11-07 moved into `tracks/sleep_edf.py` as the cfg switches
`spindle`, `context`, `night_norm`, all off by default; features checked identical);
runs: `notebooks/track_sleep_edf_raquel.ipynb`.

| # | Experiment | cfg | Why (source) | Expected before running |
|---|---|---|---|---|
| 0 | baseline (Welch band power) | `{}` | reference for rows 1–5 | — |
| 1 | switch: multitaper band power | `{"spectral_method": "multitaper"}` | lower-variance PSD on short 30-s epochs (Prerau et al. 2017) | small gain or no measurable difference |
| 2 | switch: raw periodogram | `{"spectral_method": "periodogram"}` | inconsistent, high-variance estimator (book §7.2) | **worse** — falsification candidate |
| 3 | switch: AR/Burg, order 16 (default, not tuned) | `{"spectral_method": "ar"}` | parametric vs non-parametric (teacher's START_HERE example) | uncertain — order risk (§7.9) |
| 4 | idea: spindle features (11–16 Hz Hilbert envelope: peak, peak/median, bursts of 0.5–2 s) | `{"spindle": True}` | spindles are the hallmark of N2 (Warby et al. 2014) | higher N2 recall, fewer N1/N2/N3 confusions |
| 5 | idea: per-night robust normalisation (median/IQR within each night, no labels) | `{"night_norm": True}` | removes between-subject amplitude differences (Längkvist et al. 2012) | better worst-subject κ |

Per-night normalisation uses only each night's own epochs, so it is stateless across subjects and safe to compute before the folds are cut (a z-score pooled over all recordings would leak).

### Results — round 1, run 2026-10-28 19:17 → 2026-10-29 02:29 (plan committed first: `0031216`)

Full recordings (not cropped), seed 0, all 6 configurations on the same folds and the same computer.
Raw output: `notebooks/raquel_feature_results.txt` / `.json`; script: `notebooks/run_feature_experiments.py`.
"Paired" = per-subject κ difference vs. row 0, subjects improved / total.

| # | Experiment | Full 36 (10-fold) — κ with spread | Paired (full) | Young 18 (LOSO) — κ with spread | Paired (young) | Better than baseline? | Decision |
|---|---|---|---|---|---|---|---|
| 0 | baseline (Welch) | mean 0.747 (sd 0.108, range 0.488–0.894) · macro-F1 0.657 | — | mean 0.811 (sd 0.096, range 0.468–0.896) · macro-F1 0.725 | — | — | reference |
| 1 | multitaper | mean 0.748 (sd 0.109, range 0.485–0.897) · macro-F1 0.659 | +0.001, 18/36 | mean 0.811 (sd 0.097, range 0.466–0.896) · macro-F1 0.726 | +0.000, 9/18 | no (≪ spread) | rejected — no measurable difference |
| 2 | periodogram | mean 0.747 (sd 0.109, range 0.492–0.899) · macro-F1 0.658 | +0.000, 22/36 | mean 0.813 (sd 0.092, range 0.490–0.897) · macro-F1 0.726 | +0.002, 11/18 | no (≪ spread) | **expectation falsified**: predicted worse, was not |
| 3 | AR/Burg order 16 | mean 0.749 (sd 0.109, range 0.488–0.893) · macro-F1 0.659 | +0.002, 27/36 | mean 0.814 (sd 0.092, range 0.490–0.894) · macro-F1 0.728 | +0.003, 14/18 | no (≪ spread) | rejected — gain ~50× smaller than spread; order is an untuned risk |
| 4 | spindle features | mean 0.755 (sd 0.103, range 0.510–0.892) · macro-F1 0.661 | **+0.008, 27/36** | mean 0.812 (sd 0.102, range 0.441–0.894) · macro-F1 0.724 | +0.001, 9/18 | small, full only | proposed to keep |
| 5 | per-night normalisation | mean 0.706 (sd 0.125, range 0.304–0.905) · macro-F1 0.601 | **−0.041, 14/36** | mean 0.757 (sd 0.111, range 0.527–0.920) · macro-F1 0.665 | −0.053, 5/18 | **no — worse** | **rejected (falsified idea)** |

**Conclusions**
- **Spectral estimator (rows 1–3): no measurable difference.** All within ±0.003 of Welch, against a per-subject sd of ~0.1. We keep **Welch** (default, simplest, no order parameter). The periodogram did *not* lose κ as predicted: each band power integrates ~100 PSD bins of a 30-s epoch (1/30 Hz spacing), and that integration already averages out most of the periodogram's per-bin variance.
- **Spindle features (row 4): small gain on the full cohort, none on young-only.** On the full set 27/36 subjects improved (young 14/18 and older 13/18 inside that run) and the worst subject rose 0.488 → 0.510; trained and tested on young subjects only, the gain disappears (9/18). Per-stage recall is unchanged (N2 0.82 → 0.82), so the gain is not the N2 effect we predicted.
- **Per-night normalisation (row 5): clearly worse.** N3 recall fell 0.68 → 0.45 (full) and 0.78 → 0.61 (young): normalising erases the absolute slow-wave amplitude that identifies N3. Also, each uncropped night is mostly Wake, so the median/IQR used for scaling are Wake statistics that differ from night to night. **To revisit after cropping** to the sleep period.
- **Configurations compared in this block: 5** (+ the baseline), on 2 datasets.

### Planned experiments — Sprint 2 round 2, feature extraction (Raquel), registered 2026-10-29 before running

The spectral switches showed the *frequency* description is saturated, and the weakest stage is N1 (recall 0.10). Next idea is from a different feature domain: **time context**. Budget fixed now: **2 more configurations**, same datasets, CV settings and seed; compared against row 0 above
(same computer, deterministic, per-subject κ in `raquel_feature_results.json`).

| # | Experiment | cfg | Why (source) | Expected before running |
|---|---|---|---|---|
| 6 | idea 3: neighbouring-epoch context (features of epoch t−1 and t+1 appended, 11 → 33 features) | `{"context": True}` | scorers stage with the surrounding epochs; AASM N1/REM rules are transition rules (Berry et al., AASM Manual; Supratak et al. 2017, DeepSleepNet) | **higher N1 and REM recall**; κ gain larger than rows 1–4. If N1 recall does not rise, the transition argument is wrong |
| 7 | spindle + context (candidate final feature set) | `{"spindle": True, "context": True}` | combines row 4 (kept) with row 6 | about row 6; if lower than row 6, drop spindle |

Context uses only epochs of the same night and no labels, so it cannot leak across subjects.

### Results — round 2, run 2026-10-29 15:23 → 18:08 (plan committed first: `41d77a6`)

Same datasets, folds, seed and computer as round 1. Raw output:
`notebooks/raquel_feature_results_round2.txt` / `.json`. "Paired" = per-subject κ difference, subjects improved / total.

| # | Experiment | Full 36 (10-fold) — κ with spread | Paired vs row 0 (full) | Young 18 (LOSO) — κ with spread | Paired vs row 0 (young) | N1 / REM recall (full · young) | Decision |
|---|---|---|---|---|---|---|---|
| 0 | baseline (from round 1) | mean 0.747 (sd 0.108, range 0.488–0.894) · macro-F1 0.657 | — | mean 0.811 (sd 0.096, range 0.468–0.896) · macro-F1 0.725 | — | 0.10 / 0.62 · 0.17 / 0.75 | reference |
| 6 | context (t−1, t+1) | mean 0.762 (sd 0.115, range 0.505–0.916) · macro-F1 0.677 | **+0.015, 31/36** | mean 0.824 (sd 0.111, range 0.431–0.925) · macro-F1 0.748 | **+0.014, 16/18** | 0.14 / 0.64 · 0.22 / 0.78 | **kept** — prediction confirmed |
| 7 | spindle + context | mean 0.773 (sd 0.109, range 0.506–0.916) · macro-F1 0.686 | **+0.026, 34/36** | mean 0.830 (sd 0.112, range 0.420–0.920) · macro-F1 0.753 | **+0.020, 17/18** | 0.14 / 0.66 · 0.21 / 0.79 | **kept — current best feature set** |

**Conclusions**
- **Context (row 6) is the first change that moves almost every subject.** 31/36 and 16/18 improved
  (young 17/18 and older 14/18 inside the full run). N1 recall rose 0.10 → 0.14 (full) and
  0.17 → 0.22 (young), as predicted before running; REM rose a little. The mean gain (+0.015) is
  still smaller than the between-subject sd (~0.11), but the *paired* result is consistent: the
  same subjects, same folds, and nearly all of them go up.
- **Spindle + context (row 7) beats context alone** (+0.011, 28/36 full; +0.006, 14/18 young) and
  beats spindle alone (+0.018, 33/36; +0.019, 16/18). Spindles alone gave almost nothing on young
  subjects (row 4), but on top of context they help: the burst is more informative when the model
  also sees whether the neighbouring epochs are N2.
- **Not solved: the worst subject.** SC411 (young) gets *worse* with context (0.468 → 0.431 → 0.420).
- N1 is still the weakest stage (recall ≤ 0.22): context helps but does not fix it.
- **Configurations compared so far: 7** (+ the baseline), on 2 datasets.

### Planned — Sprint 2 round 3, FE on cropped nights (Raquel), registered 2026-11-06 before running

The night cut (commit `bd0c5a4`) keeps 30 min of Wake before the first and after the last
non-Wake epoch: 192 580 → 83 800 epochs, Wake 68.6 % → 27.8 % (young 68.0 % → 19.5 %). The
notebook baseline on the cropped nights: κ 0.645 (sd 0.118) full, 0.714 (sd 0.113) young. All
round 1–2 numbers were on uncropped nights, so they must be checked again here. Budget fixed now:
**3 runs** (the baseline plus 2 configurations), same CV settings and seed, compared with each other on
the cropped nights only (not with rounds 1–2). `night_cut` is copied unchanged into
`run_feature_experiments.py`.

| # | Experiment | cfg | Why | Expected before running |
|---|---|---|---|---|
| 8 | baseline, cropped | `{}` | new reference for rows 9–10 | κ 0.645 full / 0.714 young (like the previous run). A different value means the two set-ups differ |
| 9 | spindle + context, cropped | `{"spindle": True, "context": True}` | is the round 2 choice still right once the easy Wake is gone? | mean paired Δκ > 0 with ≥ 24/36 and ≥ 12/18 subjects improving; N1 recall above row 8. If not, the round 2 gain came from Wake and the choice is revisited |
| 10 | per-night normalisation, cropped (**re-test of row 5**) | `{"night_norm": True}` | row 5 was rejected with the explanation that median/IQR were Wake statistics; cropping removes most of that Wake | if that explanation is right: a smaller loss than row 5 (Δκ above −0.041 full / −0.053 young) and a smaller N3 recall drop. **Adopted only if** mean Δκ ≥ 0 and ≥ half the subjects improve on both datasets; otherwise it stays rejected and the report says so |


### Results — round 3, run 2026-11-06 23:53 → 2026-11-07 01:02 (plan committed first: `15ca25d`)

Cropped nights (83 800 epochs), same CV settings, seed and computer as rounds 1–2. Raw output:
`notebooks/raquel_feature_results_round3.txt` / `.json`. "Paired" = per-subject κ difference vs
row 8, subjects improved / total.

| # | Experiment | Full 36 (10-fold) — κ with spread | Paired vs row 8 (full) | Young 18 (LOSO) — κ with spread | Paired vs row 8 (young) | Recall N1 / N3 / REM (full · young) | Decision |
|---|---|---|---|---|---|---|---|
| 8 | baseline, cropped | mean 0.647 (sd 0.118, range 0.351–0.819) · macro-F1 0.661 | — | mean 0.716 (sd 0.114, range 0.347–0.823) · macro-F1 0.717 | — | 0.19 / 0.69 / 0.64 · 0.26 / 0.79 / 0.77 | new reference |
| 9 | spindle + context, cropped | mean 0.681 (sd 0.126, range 0.369–0.852) · macro-F1 0.692 | **+0.035 (sd 0.023), 34/36** | mean 0.751 (sd 0.125, range 0.325–0.854) · macro-F1 0.748 | **+0.035 (sd 0.028), 17/18** | 0.23 / 0.70 / 0.69 · 0.30 / 0.81 / 0.82 | **kept** — prediction confirmed |
| 10 | per-night norm, cropped (re-test of row 5) | mean 0.634 (sd 0.108, range 0.377–0.813) · macro-F1 0.641 | −0.013 (sd 0.086), 17/36 | mean 0.690 (sd 0.107, range 0.423–0.838) · macro-F1 0.695 | −0.026 (sd 0.071), 6/18 | 0.15 / 0.58 / 0.70 · 0.24 / 0.68 / 0.79 | **still rejected** — adoption rule not met |

**Conclusions.**
- **Row 8 reproduces the baseline** within 0.002 (0.647 vs 0.645 full, 0.716 vs 0.714 young),
  so the copy of `night_cut` matches. Cropping lowers κ by about 0.10 on both datasets: the
  uncropped numbers were inflated by easy Wake, and κ is now below the human ceiling (~0.76).
- **Spindle + context survives cropping, and the gain is larger** than on whole nights (+0.035 vs
  +0.026 full; +0.035 vs +0.020 young), with 34/36 and 17/18 subjects improving. N1 recall rose
  (0.19 → 0.23 full, 0.26 → 0.30 young), as predicted. The round 2 choice is confirmed, not an
  effect of Wake. The mean gain is still smaller than the between-subject sd (~0.12), but larger
  than the paired sd.
- **Same exception as before: SC411** (young) is the only young subject that gets worse
  (0.347 → 0.325). The floor of the young subset still drops while the mean rises.
- **Per-night normalisation, re-tested:** the loss halved (−0.041 → −0.013 full, −0.053 → −0.026
  young) and the N3 recall drop shrank (0.68 → 0.45 before vs 0.69 → 0.58 now, full). So the
  Wake explanation is **partly supported**: the Wake was part of the problem, but not all of it.
  The rule registered before running (Δκ ≥ 0 and ≥ half the subjects on both datasets) is not met
  (17/36, 6/18), so it **stays rejected**. Noted, not acted on: it raised the worst subjects
  (young SC411 0.347 → 0.423; full minimum 0.351 → 0.377), but that reading was not registered
  before running.
- **Configurations compared so far: 9** (+ the 2 baselines), on 2 datasets.



### Results — feature selection, rows 17–18 (Rafa), run 2026-11-20 (`813038e`)

Both selectors keep **k = 21 of the 42 features**, are refit inside each training fold, and use the row 15
features, folds, balanced RF and seed. Per-subject κ: `notebooks/rf_anova_k21_per_subject_*.csv`,
`notebooks/rf_tree_per_subject_*.csv`.

| # | Experiment | Full 36 (10-fold) — κ with spread | Paired vs row 15 (full) | Young 18 (LOSO) — κ with spread | Paired vs row 15 (young) | Decision |
|---|---|---|---|---|---|---|
| 15 | all 42 features (reference) | mean 0.692 (sd 0.118, range 0.412–0.849) | — | mean 0.763 (sd 0.093, range 0.530–0.851) | — | reference |
| 17 | filter: ANOVA F-test, best 21 | mean 0.640 (sd 0.110, range 0.438–0.811) | **−0.052, 6/36** | mean 0.743 (sd 0.107, range 0.502–0.855) | −0.020, 3/18 | **rejected** |
| 18 | embedded: tree importance above the median (21) | mean 0.665 (sd 0.118, range 0.462–0.837) | −0.026, 7/36 | mean 0.746 (sd 0.101, range 0.479–0.852) | −0.018, 4/18 | **rejected** |

**Conclusions**
- ANOVA lowers κ: REM recall 0.70 → 0.59 and REM → N2 0.17 → 0.29 (full). It drops `spindle_count` (+ its
  prev/next copies), the main N2-vs-REM cue for young subjects: in the full run young subjects fall −0.079
  (18/18 worse) and older −0.025 (12/18).
- Tree importance loses half as much on full (−0.026, REM → N2 0.17 → 0.19) and the same on young; the worst
  subject rose on full (SC470 0.412 → 0.462) but fell on young (SC411 0.530 → 0.479).
- Neither selector beats all 42 features, so `select="none"` stays.

### Results — gradient boosting and age-matched models, rows 19–20 (Rafa), run 2026-11-21 

Reference = row 15 (RF). Row 19: sklearn `HistGradientBoostingClassifier` (learning
rate 0.1, 100 rounds, 31 leaves, min 20 per leaf, early stopping off, seed 0), same 42 features and folds, no
selection; first with `class_weight="balanced"` (as the RF), then with `class_weight=None`. Row 20: RF trained and tested only within each age group (young-only LOSO = row 15 young; older-only LOSO on the 18 older subjects), compared per subject with the mixed full run of row 15 (folds differ: LOSO vs 10-fold). Scripts and per-subject κ: `notebooks/run_gb_36_subjects.py`, `gb_per_subject_*.csv`, `rf_age_group_per_subject_full.csv`.

| # | Experiment | Full 36 — κ with spread | Young 18 — κ with spread | Paired vs row 15 | Decision |
|---|---|---|---|---|---|
| 15 | RF, one mixed model (reference) | mean 0.692 (sd 0.118) | mean 0.763 (sd 0.093) | — | reference |
| 19a | gradient boosting, balanced | mean 0.675 (sd 0.125, range 0.373–0.850) | mean 0.746 | lower (full 0.692 → 0.675) | rejected |
| 19b | gradient boosting, `class_weight=None` | mean 0.694 (sd 0.117, range 0.397–0.844) | mean 0.759 (sd 0.085, range 0.514–0.844) | +0.002 (sd 0.018), 20/36, p = 0.53 · −0.004 (sd 0.029), 5/18, p = 0.15 | **no measurable difference** — RF kept |
| 20 | age-matched RF: older-only (18) · young-only (18) | older-only mean 0.612 (sd 0.077, range 0.442–0.764) | young-only mean 0.763 (sd 0.093, range 0.530–0.851) | older: mixed 0.630 → 0.612, −0.018 (sd 0.039), 4/18, p = 0.024 · young: 0.753 → 0.763, +0.010 (sd 0.031), 9/18, p = 0.58 | **rejected** — one mixed model kept |

**Conclusions**
- Gradient boosting: κ within the spread of the RF, so the RF (already the reference) stays. With
  `class_weight=None` balanced accuracy is higher (+0.018, 31/36, p < 0.001 full; +0.014, 15/18, p = 0.004 young) and N1 recall rises
  0.25 → 0.33 (full), 0.28 → 0.36 (young), but κ, the primary metric, does not move.
- Age-matched models: no gain for either age group; with older-only training N3 recall is 0.55 (44 % predicted as
  N2) and REM recall 0.55.

### Results — HMM smoothing and 1-D CNN, rows 21–22 (Raquel), run 2026-11-23

Reference = row 15, same folds. Raw output: `notebooks/raquel_hmm_results.txt` /
`.json`, `notebooks/raquel_cnn_results.txt` / `.json`; scripts `run_hmm_experiment.py`, `run_cnn_experiment.py`.
Row 21: transition matrix counted on the **training nights of each fold only**, Viterbi on the RF probabilities of
each test night; a 3-epoch majority vote as a non-learned reference; seeds 0, 1, 2 on full (seed noise), seed 0 on
young; scored on cut nights, whole test nights and the sleep ± 30 min window. Row 22: 1-D CNN on the raw EEG,
EOG, EMG of epochs t−1, t, t+1 (3 × 9000 samples), S2 band-pass, per-night median/IQR scaling; 4 conv blocks,
~87 000 weights; class-weighted loss (balanced, as the RF); 8 passes, Adam lr 1e-3, batch 256, no early stopping,
no tuning, seed 0; same 10 folds as row 15 (full only).

| # | Experiment | κ with spread (cut nights) | Whole nights · window | Paired vs row 15 | Decision |
|---|---|---|---|---|---|
| 21 | RF + HMM smoothing | full 0.685 (sd 0.128, range 0.391–0.856) · young 0.762 (sd 0.090, range 0.517–0.872) | whole: full 0.787 vs RF 0.776 · young 0.855 vs 0.835 — window: full 0.684 vs 0.690 | cut / window: −0.007, 15/36 · −0.002, 7/18; whole: +0.011, 18/36, p = 0.19 · +0.020, 13/18, p = 0.018 | **rejected** |
| 21 | 3-epoch majority vote (reference) | — | — | ±0.002 everywhere | no effect |
| 21 | seed noise of the RF (seeds 0 / 1 / 2, full) | 0.692 / 0.692 / 0.693 | — | — | the spread of a re-run is ≈ 0.001 |
| 22 | 1-D CNN on the raw signals | full 0.685 (sd 0.092, range 0.508–0.865) | whole: 0.772 (sd 0.093, range 0.542–0.904) vs RF 0.776 | cut −0.006, 16/36, p = 0.57 · whole −0.004, 14/36, p = 0.48 | **no measurable difference** — kept as the compared alternative |

Recall, CNN vs RF (row 22): N1 0.66 vs 0.25, N3 0.91 vs 0.74, REM 0.87 vs 0.70, N2 0.65 vs 0.86; macro-F1 0.733 vs
0.702; worst subject 0.508 vs 0.414.

**Reading.**
- **HMM: not kept.** On cut nights and on the window it does not help; the whole-night gain comes only from Wake
  outside the sleep period, and N1 recall halves (0.25 → 0.13, macro-F1 0.702 → 0.675) because short N1 runs are
  "corrected" to N2/W.
- **Seed noise of the RF is ≈ 0.001**, so differences of that size are noise.
- **CNN: same κ, different errors** — much better on N1, N3 and REM, worse on N2. κ (primary metric) unchanged,
  so the RF stays the reference; the CNN adds a PyTorch dependency outside the lock file (since added, `03c8d05`).

### Results — all 68 training subjects, rows 23–25 (Rafa), run 2026-11-24 → 2026-11-25 (`dec4d0b`, `796e033`, `4005e0d`)

The remaining 32 Sleep-Cassette subjects were downloaded (hold-out excluded): **68 subjects = 18 young + 50 older**
(133 nights), 10-fold GroupKFold by subject, seed 0. Rows 23–25 are comparable with each other, **not** with
rows 2–22 (the population is now ~¾ older: 18 × 0.75 + 50 × 0.63 ≈ 0.663). Scripts and
raw output: `notebooks/rf_all_subjects_per_subject_full.csv`, `run_cnn_all_subjects.py`,
`cnn_all_subjects_results.txt` / `.json`, `run_cnn_lstm_all_subjects.py`, `cnn_lstm_sqrt_es15_results.txt` / `.json`.

| # | Experiment | κ with spread, cut nights (68) | Whole nights | Paired | Decision |
|---|---|---|---|---|---|
| 23 | RF, row 15 set-up on 68 subjects | mean 0.663 (sd 0.119, range 0.394–0.863) · young 18: 0.746 · older (previous 18): 0.650 · older (new 32): 0.623 | — | same 36 subjects as row 15: 0.692 → 0.698, +0.007 (sd 0.037), 17/36, p = 0.52; older +0.020 (11/18, p = 0.08) · young −0.007 (6/18, p = 0.21) | **new reference** — more subjects gave the RF no measurable gain |
| 24 | 1-D CNN of row 22 on 68 subjects | mean 0.662 (sd 0.107, range 0.359–0.865) | 0.760 (sd 0.088, range 0.515–0.915) | vs RF row 23: −0.001, 30/68, p = 0.74 · young −0.022, older +0.007 | **no measurable difference** |
| 25 | CNN + BiLSTM instead of the CNN | mean 0.715 (sd 0.097, range 0.463–0.896) | 0.804 (sd 0.083, range 0.507–0.916) | vs RF: +0.053, 44/68, p = 0.00012 (young +0.003, older +0.071) · vs CNN (row 24): +0.054, 56/68, p = 1e-06, whole nights +0.044, 56/68, p = 4.6e-07 | **kept — best so far** |


**Conclusions**
- **Row 23 is the new reference for the 68-subject set.** The older subjects are harder (0.623 for the new 32).
- **Row 24: the CNN again matches the RF** (−0.001, p = 0.74), with the same trade-off as row 22 (minority stages vs N2).
- **Row 25 is the first clear gain over the RF** (+0.053, 44/68, p = 0.00012), mostly on older subjects (+0.071; young
  +0.003). 



### Planned — final model choice: RF, CNN + BiLSTM, or their average, registered 2026-11-29 before running

The two single models are both logged on all 68 subjects: the RF (row 23; whole nights 0.758, row 27) and the
CNN + BiLSTM (row 25; run again in `notebooks/track_sleep_edf_cnn.ipynb` through `track.evaluate()`: cut 0.724,
whole 0.807, row 28). They make different errors (RF better on N2, CNN + BiLSTM on N1, N3 and REM), so averaging their
probabilities (soft voting) is a candidate final model. This plan is fixed before section 11 of the CNN notebook
is run. Budget: **3 candidates, 1 combination weight, no other variants.**

| # | Candidate | How | Why |
|---|---|---|---|
| A | RF | final RF of row 23 (42 features, balanced, 200 trees, seed 0), trained on cut nights, probabilities saved per fold | the feature-based reference |
| B | CNN + BiLSTM | the notebook run (row 25 settings), out-of-fold probabilities saved by its 10 folds | the best single model so far |
| C | RF + CNN average | P = 0.5 × P_RF + 0.5 × P_CNN per epoch → stage with the highest P | the two models make different errors |

**Fixed in advance.**
* Same 10 folds for all three: `track.evaluate()` on whole-night rows, cut-window training mask, `cfg={"cv_max_splits": 10, "seed": 0}`. The RF is re-run with these folds (they differ from row 23's, see the CNN notebook, section 3e).
* The weight is **0.5 / 0.5**. No other weight is tried; a weight tuned on these folds would be chosen on the test subjects.
* Primary comparison: **C vs B** (the average against the better single model), per subject, cut nights (comparable with the other rows) and whole nights (the hold-out protocol). Paired Wilcoxon over the 68 subjects.

**Expected before running.** Per stage, C should land between A and B (more N2 than B, less N1/N3/REM). Overall, at most a small gain over B: B is clearly the stronger model (+0.062 κ vs A) and usually the more confident one, so it should decide most disagreements.

**Decision rule.**
* **C becomes the final model only if** its mean κ is higher than B's on **both** cut and whole nights **and** the paired test C vs B gives p < 0.05 on cut nights.
* Otherwise **B (CNN + BiLSTM alone)** is kept as the final model: the simpler of the two, one model to train and submit.
* Either way, the **whole-night** κ (mean ± sd across subjects) of the chosen candidate goes into `EXPECTED_SCORE.md`, and the result of C is logged as its own row, kept or not.

### Results — final model choice, row 29 (Rafa), run 2026-11-29 (plan committed first: `0e5e157`; results `11daa35`)

Section 11 of `notebooks/track_sleep_edf_cnn.ipynb`; the three candidates on the same 10 folds (68 subjects,
`track.evaluate()`, cut-window training, whole nights scored). Per-subject κ: `notebooks/ensemble_per_subject.csv`;
RF probabilities on these folds: `notebooks/rf_oof_proba_cnnfolds.npz`. "Paired" = per-subject κ difference of C
vs the stated candidate, Wilcoxon p.

| # | Candidate | Cut nights — κ with spread | Whole nights — κ with spread | Paired (C vs …) | Decision |
|---|---|---|---|---|---|
| A | RF (42 features, balanced, 200 trees, seed 0) | mean 0.659 (sd 0.117) | mean 0.761 (sd 0.103) | cut +0.092, 60/68, p = 1.6e-11 | rejected |
| B | CNN + BiLSTM (row 28) | mean 0.724 (sd 0.088, range 0.409–0.913), pooled 0.740, macro-F1 0.753 | mean 0.807 (sd 0.072, range 0.568–0.933), pooled 0.808 | cut +0.027, 54/68, p = 2.8e-07 (young +0.044, older +0.021) · whole +0.025, 56/68, p = 7.1e-08 | rejected — beaten by C |
| C | **RF + CNN average, 0.5 / 0.5** | mean **0.751** (sd 0.084, range 0.454–0.919), pooled 0.764, macro-F1 0.765 | mean **0.831** (sd 0.071, range 0.605–0.941), pooled 0.832 | — | **kept — final model** |

Recall, cut nights — B vs C: W 0.91 → 0.93, N1 0.49 → 0.39, N2 0.79 → 0.87, N3 0.85 → 0.82, REM 0.84 → 0.83;
worst subject (SC461) 0.409 → 0.454.

**Conclusions**
- **The registered rule is met:** C has a higher mean κ than B on cut (0.751 vs 0.724) and whole nights (0.831 vs
  0.807), and the paired test on cut nights gives p = 2.8e-07 (< 0.05). C becomes the final model. Its whole-night κ
  0.831 (sd 0.071) is the number registered in `EXPECTED_SCORE.md`.
- **Expectation vs result:** per stage C lands between A and B as predicted (N2 gets the RF's strength, N1 and N3
  move toward the RF), but the gain over B (+0.027, 54/68) is larger than the "at most a small gain" predicted
  before running.
- **Only one weight was tried (0.5 / 0.5), fixed in advance;** no tuning on these folds, as registered.

### Results — hold-out, row 30 (Rafa), predicted once, 2026-11-30 (estimate registered first: `50a4ceb`; frozen model `1b16906`; scoring `e7c4037`)

Expected score registered before the hold-out data was downloaded (`EXPECTED_SCORE.md`): whole nights κ
**0.832 ± 0.027** across the 10 folds (range 0.796–0.883). Then the 10 hold-out subjects (SC408 … SC480, 20
nights, 54 340 epochs) were downloaded into a separate folder and every epoch of the whole recordings was predicted
with `write_submission()` → `predictions.csv`: RF refit on all 68 subjects (same settings and training rows as in
CV), CNN = the 10 saved fold networks, probabilities averaged. No integrity filtering and no night cut at inference
(the cut uses labels; every epoch must be predicted, as in the CV test folds). Scored once with `score_submission()`
(section 12 of the CNN notebook). Per-subject κ: `notebooks/holdout_per_subject.csv`.

| Scoring (10 hold-out subjects) | κ with spread | Other |
|---|---|---|
| **whole nights** | **0.828** (sd 0.099, range 0.563–0.913), pooled **0.825** | macro-F1 0.800, accuracy 0.913; recall W 0.97, N1 0.42, N2 0.90, N3 0.89, REM 0.86 |
| sleep ± 30 min | 0.769 (sd 0.100, range 0.562–0.895), pooled 0.787 | macro-F1 0.798 |

**Conclusions**
- **Within the registered range:** pooled 0.825 vs 0.832 ± 0.027, 0.26 SD below the fold mean; per subject 0.828
  vs 0.831 in CV (95 % CI of a 10-subject mean ≈ ± 0.07).
- **One weak subject, SC456 (0.563):** its second night has 4.1 h of almost flat EEG after waking (SD 0.9 µV vs
  24.5 µV in Wake; electrodes off), scored W by the expert, predicted N2 (489/493 epochs); the integrity check
  flags only 117 of them (peak-to-peak ≈ 5.5 µV, threshold 5 µV) and acts on training only; plus an unusual N1
  share (42 % / 32 % of the sleep window vs 10.5 % in CV). Without SC456 the other 9 subjects score 0.857 (sd 0.036).
- **Reported as it is, model not changed after scoring.** Lessons for a next version (not applied): an inference-side
  rule for epochs without usable signal, an SD-based flatness threshold.



## Comparison budget — what we did and how many configurations we compared

**Approach used: a comparison budget, not a DEV set.** Before each block of experiments we wrote the list and the
number of configurations into this file (rounds 1–3 of the features, the preprocessing switches, the final model
choice), compared each against a reference on the same folds, and read a difference smaller than the spread across
subjects as "no measurable difference; we kept the simpler one" (rows 3, 9, 19, 22, 24, 28). No subjects were held
back as a DEV set: the cohort was 36 subjects (18 young) when the comparisons started. The unbiased number is the
**hold-out**, scored once with a frozen model after registering the expected score (row 30).

| Block | Registered before running? | Budget | Configurations compared (iteration rows) | Count |
|---|---|---|---|---|
| Features, round 1  | yes, 2026-10-28 (`0031216`) | 5 | multitaper, periodogram, AR (row 3); spindle (4); per-night normalisation (5) | 5 |
| Features, round 2 | yes, 2026-10-29 (`41d77a6`) | 2 | context (6); spindle + context (7) | 2 |
| Preprocessing  | yes, 2026-10-31 (`a87ba9e`) | 3 | S1 (8), S2 (9), S3 (10) | 3 |
| Features, round 3, cut nights | yes, 2026-11-06 (`15ca25d`) | 2 (+ baseline, row 11) | spindle + context (12); per-night normalisation re-test (13) | 2 |
| S2 re-test on cut nights | no  | — | row 14 | 1 |
| Feature selection | no  | — | ANOVA (17), tree importance (18) | 2 |
| Classifier alternatives  | no | — | gradient boosting balanced / None (19, the second chosen after seeing the first); age-matched models (20) | 3 |
| Post-processing and deep models | no | — | HMM + 3-epoch majority vote (21); 1-D CNN (22); CNN + BiLSTM (25) | 4 |
| Final model choice | yes, 2026-11-29 (`0e5e157`) | 3 candidates, 1 weight | A = RF (row 23) and B = CNN + BiLSTM (row 28) already existed; new: C = average 0.5 / 0.5 (29) | 1 |
| **Total** | **13 inside a registered budget** | |  | **23** |

**Conclusions:**
- **23 configurations were compared, on the evaluation folds** (there was no separate DEV set). 13 were inside a
  budget written down before running; 10 were added afterwards, without a budget and a prediction written down before running.
- **The development κ is therefore optimistically biased by selection.** We expect the bias to be small: most
  options were rejected, and the final choice was made on a large paired margin
  (C vs B: 54/68 subjects, p = 2.8e-07, row 29). 
- **The hold-out confirms it:** 0.825 pooled vs the registered 0.832 ± 0.027 (row 30), within range.
- Rows 2–22 (36 subjects), rows 23–25 (68 subjects) and rows 28–29 (folds built by `evaluate()`) use different
  folds; rows are compared only within a group run on the same folds.


## Decision log — the choices behind the numbers


| Pipeline module | Option chosen | Alternative(s) considered | Why this one (one sentence) | Iteration | Revised later? |
|---|---|---|---|---|---|
| 1. Data loading | **68 training subjects** (18 young + 50 older), both nights of a person in the same fold. The 10 hold-out subjects are never used for training. Rows 1–22 used 36 subjects. | the 3-subject smoke set; the young SC-20 subset only | The mix of ages matches the hold-out (25–88 years). More subjects gave the RF no clear gain (0.692 → 0.698). Young-only (LOSO) kept as a second protocol to compare with papers | rows 1–2, 23 | **yes** — extended from 36 to 68 subjects (row 23); rows 2–22 are not comparable with rows 23 onwards |
| 1b. Night cut | Train on the sleep period ± 30 min of Wake. Test and submit on whole nights (the ± 30 min window is also reported). | whole nights for training | whole nights are 69 % Wake, which inflates κ above the human ceiling (baseline 0.747 → 0.647 on purpose); the hold-out is scored on whole nights, so we test on them: RF whole 0.758 vs cut 0.663 (row 27) | rows 11–16, 27, 30 | **yes** — feature gain re-tested on cut nights (row 12), whole-night scoring added (rows 16, 27).  |
| 2. Preprocessing | S2: 0.3–30 Hz band-pass on EEG and EOG; Integrity check on training data only: removes broken nights and epochs with no signal. | none; S1 (EEG only); S3 wavelet denoising (db4) | S2 never lowered κ (0.748 → 0.761, p = 0.29) and lifted the worst subject (SC411 0.484 → 0.732); S3 lowered N2 recall and κ;  | rows 8–10, 14, 26 | **yes** — re-tested on cut nights (row 14) and kept for the worst subject although the mean did not move (+0.011, p = 0.24). Integrity check was manual at first and automated later (row 26).  |
| 3. Feature extraction | Welch band power + 11 supplied features + spindle features (sigma Hilbert envelope) + previous/next epoch (context) → 42 features | multitaper, periodogram, AR band power; per-night normalisation | spectral estimators made no measurable difference, so the simplest stays; spindle + context improved 34/36 (κ 0.747 → 0.773 full, 0.811 → 0.830 young); normalisation lost N3 | rows 3–7 | **yes** — spindle + context was re-tested on cut nights (row 12, still +0.035); per-night normalisation re-tested (row 13), still rejected |
| 4. Feature selection | `select="none"` — all 42 features | ANOVA `SelectKBest` (k = 21), tree importance (above the median)  | both lowered κ (−0.052 and −0.026); ANOVA dropped `spindle_count`, a key cue for the young subjects  | rows 17–18  | no |
| 5a. Classification (features) | supplied random forest, 200 trees, `class_weight="balanced"`, seed 0, on the 42 features | gradient boosting (balanced / None), age-matched models (older-only 0.612, −0.018, p = 0.024) | GB gave the same κ (+0.002, p = 0.53) and age-matched models were not better; balanced weighting kept so N1 is not ignored | rows 15, 19–20, 23 | yes  -  the RF was just a part of the final ensemble  |
| 5b. Classification (raw signals) | **CNN + BiLSTM**: 4 conv blocks per 30-s epoch → bidirectional LSTM (128) over 20 epochs; input of all three channels with S2 band-pass, per-night median/IQR scaling; sqrt class weights; early stopping on 3 training subjects; seed 0; 10 fold networks | 1-D CNN on 3 epochs | On 68 subjects, +0.053 κ vs RF (44/68 subjects, p = 0.00012) and +0.054 vs the 1-D CNN; the 1-D CNN on 3 epochs only tied the RF (row 24) | rows 22, 24, 25, 28 | yes - the model was just a part of the final ensemble |
| 5c. Post-processing | none | HMM smoothing after the RF, 3-epoch majority vote | HMM gave no gain on cut nights; the whole-night gain (+0.011, p = 0.19) comes only from Wake outside sleep; N1 recall halves (0.25 → 0.13) | row 21  | no |
| 5d. **Final model** (ensemble) | **RF + CNN + BiLSTM, average of the probabilities, weight 0.5 / 0.5** fixed in advance; RF refit on all 68 subjects, CNN = the 10 fold networks | RF alone (A); CNN + BiLSTM alone (B) | the registered rule was met: C beats B on cut (0.751 vs 0.724, +0.027, 54/68, p = 2.8e-07) and whole nights (0.831 vs 0.807, +0.025, p = 7.1e-08); N2 recall 0.79 → 0.87 while keeping most of N3 and REM | rows 28–29  | no - model frozen before holdout was tested |
| 6. Inference | The final model from 5d, frozen. Every epoch of the whole hold-out nights is predicted (no night cut; integrity check on training data only) | predicting only the cut sleep period | the hold-out is scored on full recordings and label-based cropping cannot be applied to it; | row 30  | no — model not changed after scoring |
| 7. Reporting | Subject-wise 10-fold cross-validation (LOSO for the young subjects in rows 2–22). κ with mean, sd and range across subjects, macro-F1, per-stage recall. Scored on cut nights, whole nights and the sleep ± 30 min window. | random epoch split | a random epoch split gave κ 0.899 vs 0.731 subject-wise; the window score is the one comparable with papers | rows 2, 21, 27–30 | **yes** — whole-night and window scoring added later (rows 16, 21, 27) |


## Revisions — the ones that went **backwards** (Criterion 9's actual evidence)

The place a number downstream sent us back **up** the pipeline. 

| # | The downstream result that triggered it | Which earlier decision it indicted | What you changed | What happened to the metric |
|---|---|---|---|---|
| 1 | whole-night κ at or above the human ceiling (full 0.773, young 0.830 vs κ ≈ 0.76) with 69 % of the epochs Wake (rows 2–7) | stage 1 — training and testing on whole recordings | cropped every night to sleep ± 30 min of Wake (row 11) and re-ran the feature choice on the cut nights (row 12) | κ fell on purpose (full 0.747 → 0.647 for the baseline); the spindle + context gain **survived** (+0.035, 34/36), so it reflects sleep stages, not Wake — kept |
| 2 | per-night normalisation lost N3 (recall 0.68 → 0.45, row 5); hypothesis: the night's median is dominated by Wake | stage 3 — the rejection of per-night normalisation | re-tested it on cut nights (row 13) | loss halved (−0.041 → −0.013) but still negative — explanation only partly right, still not kept |
| 3 | after the night cut the worst subject SC411 fell to κ 0.351 (rows 11–12) | stage 2 — no preprocessing on the cut pipeline | re-tested the S2 band-pass on cut nights (row 14) | mean +0.011 (not significant), **worst subject 0.351 → 0.495** — kept |
| 4 | gradient boosting with `class_weight="balanced"` lowered κ (0.692 → 0.675, row 19) | stage 5 — the imbalance setting carried over from the RF | re-ran it with `class_weight=None` | κ back to 0.694, balanced accuracy +0.018 (31/36) — but no κ gain over the RF, so the RF stayed |
| 5 | with 68 subjects the RF did not improve (+0.007, p = 0.52, row 23) and the 1-D CNN only matched it (−0.001, p = 0.74, row 24) although their errors differ (N1 recall 0.67 vs 0.22, N2 0.65 vs 0.86) | stage 5 — a single classifier, and the earlier rejection of the RF | added temporal context to the network (CNN + BiLSTM, row 25), then brought the RF back and averaged both (row 29) | row 25: +0.053 vs RF; row 29 (RF + CNN average): +0.027 vs CNN + BiLSTM alone on cut nights, whole-night κ 0.831 — kept as final model |

Not a revision: after the hold-out (row 30) the weak subject SC456 (κ 0.563, 4.1 h of almost flat EEG after
waking) suggested we could have implemented a rule for epochs without usable signal. It was **not applied**, the finalized model stays
frozen as scored.

## Who did what

One line per person per iteration.

| Iteration | Who | Modules / tasks owned | Reviewed by |
|---|---|---|---|
| rows 1, 11, 15–16. | Rafa | project management, module 1 (data loading, supplied baseline), night cut, full pipeline integration, cut vs whole check.   | All |
| rows 17–20, 23–25 | Rafa | Module 4 (feature selection), module 5 (gradient boosting, age-matched models, RF / CNN / CNN + BiLSTM) | All |
| rows 28–30 | Rafa | CNN + BiLSTM harness run, final model (RF + CNN average), hold-out evaluation | All |
| rows 2–7, 12–13 | Raquel | Module 3 (feature extraction: spectral switches, spindle, per-night normalisation, context) | All |
| rows 21–22, 27 | Raquel | Module 5 alternatives (HMM smoothing, 1-D CNN) | All |
| rows 8–10, 14, 26 | Francesca | Module 2 (preprocessing), data integrity check in all pipelines | All |

## Final numbers

Final model: night cut for training, 0.3–30 Hz band-pass on EEG and EOG, then the 50/50 average of a random forest (42 features) and a CNN + BiLSTM (frozen at `1b16906`).

| | Value | Under what split |
|---|---|---|
| Primary metric, development (mean + spread) | **κ 0.831** (sd 0.071, range 0.605–0.941) on whole nights. κ 0.751 (sd 0.084) on cut nights |  68 subjects, 10-fold CV by subject (the folds of the final choice, row 29); trained on cut nights, scored on whole nights  |
| Secondary metrics (macro-F1 / balanced accuracy / per-class recall) | whole nights: macro-F1 0.774, balanced accuracy 0.776, accuracy 0.918, recall W 0.98, N1 0.39, N2 0.87, N3 0.82, REM 0.83.  | same folds |
| Held-out set — **scored once, never tuned against** | **κ 0.828** (sd 0.099, range 0.563–0.913), pooled **0.825**. Within the registered estimate 0.832 ± 0.027 (row 30). For comparison, the sleep ± 30 min window: **κ 0.769** (sd 0.100, range 0.562–0.895). Secondary metrics: macro-F1 0.800, accuracy 0.913, per-stage recall.   | 10 hold-out subjects, whole nights |
| Supplied baseline, same harness | whole nights 0.747 (sd 0.108, range 0.488–0.894) (row 2); cut nights 0.647 (full) / 0.716 (young) (row 11). Not re-run on the 68 subjects | 36 subjects, 10-fold (full) / 18 subjects, LOSO (young), seed 0 |
| Yardstick from the dataset card (human ceiling / benchmark / chance) | human κ ≈ 0.76; strong published subject-wise models κ ≈ 0.79–0.82; chance κ = 0  | - |
| **Configurations compared** before settling (a number) | **23** (13 inside a budget registered before running, see the comparison budget) | **on the evaluation folds**, no separate DEV set  |
| How option comparison was kept separate from final reporting | budgets fixed in advance; differences inside the spread read as no difference; the hold-out was scored once, after freezing the model and registering the expected score | - |



## Comparison: our final model vs literature

Only numbers that can be compared are used. Papers report one κ **pooled** over all test epochs and crop the nights to sleep ± 30 min, so we compare with our **pooled κ on cut nights**: development (68 subjects, 10-fold by subject) **0.764** (macro-F1 0.765, accuracy 0.830) and hold-out sleep ± 30 min window **0.787** (10 subjects, 95 % CI ≈ ± 0.07).
Our whole-night κ (0.831 / 0.828) is inflated by Wake and is **not** comparable. Literature numbers are as listed in Van Der Donckt et al. 2023 (Table 3) and the papers' abstracts.

| Paper | Their setup | Their result (κ / macro-F1 / accuracy) | Ours | Differences and limits |
|---|---|---|---|---|
| Van Der Donckt et al. 2023: CatBoost on hand-made features (closest to our RF) | Sleep-EDF SC-78, 10-fold by subject, sleep ± 30 min | 0.766 / 0.775 / 0.831 | final model 0.764 / 0.765 / 0.830; RF alone 0.674 / 0.680 / 0.769 | Same protocol, but 78 vs 68 subjects (we hold out 10), 2 EEG channels + 1048 features vs 1 EEG + 42. Our final model matches them; the RF alone is clearly lower. |
| Supratak et al. 2017: DeepSleepNet (CNN + BiLSTM, closest to our CNN + BiLSTM) | Sleep-EDF SC-20 (20 young), 20-fold, 1 subject per fold, sleep ± 30 min | 0.76 / 0.769 / 0.820 | CNN + BiLSTM 0.731 / 0.748 / 0.802; final model 0.764 / 0.765 / 0.830 | Their subjects are all young (25–34); ours are about ¾ older, who score lower in every run (row 23: young 0.746, older 0.623–0.650). 1 EEG channel vs our EEG + EOG + EMG. |
| Liu et al. 2025: MultiScaleSleepNet (CNN + BiLSTM + attention) | Sleep-EDFx (197 recordings), one fixed 80/10/10 split by subject | 0.80 / 0.811 / 0.856 | final model 0.764 / 0.765 / 0.830; hold-out window 0.787 | One split, no spread, ~10 % of subjects as test set; cropping not stated; their BiLSTM runs inside one epoch, ours across 20 epochs. A 0.03 gap is inside the spread between subjects (sd ≈ 0.10). |
| Supratak & Guo 2020: TinySleepNet (small CNN + LSTM) | Sleep-EDF SC-78, 10-fold by subject, sleep ± 30 min | 0.770 / 0.781 / 0.831 | CNN + BiLSTM 0.731 / 0.748 / 0.802; final model 0.764 / 0.765 / 0.830 | Same protocol as ours, but 78 vs 68 subjects and 1 EEG channel. Our CNN + BiLSTM alone is lower; the final model is similar. |
| Fernandez-Blanco et al. 2020, *Soft Computing* 24: majority vote of CNNs (Fpz-Cz, Pz-Oz, both channels) | Sleep-EDF SC (20 young), leave-one-patient-out, **whole nights, not cropped** | 0.850 (sd 0.05) / F1 0.61 / acc 0.927; best single CNN 0.849 / 0.74 / 0.927 | compare with our whole nights: final model 0.831 (sd 0.071) / macro-F1 0.774 / acc 0.918 (hold-out 0.828) | Whole-night κ is inflated by Wake, as ours. All-young subjects. Their vote did **not** beat their best single CNN; ours did (+0.025 κ over the CNN + BiLSTM on whole nights). Their F1 definition is not stated. |

No paper that averages a feature-based model with a raw-signal network (like our final model) was found; the last ensemble paper above combines networks of the same kind.

**Conclusions**
- Our final model reaches scores similar to the published ones (pooled κ 0.764 vs 0.766 for the best classical pipeline, 0.76–0.80 for the CNN + BiLSTM papers), even though input channels, folds, subjects and the general setup differ. All of these sit around the human ceiling (κ ≈ 0.76).
- The gain over our own single models is clear (RF 0.674 → final 0.764 pooled). Averaging two different model types helped us more (+0.027 κ) than the ensembles of same-type networks in the literature (none for the Fernandez-Blanco paper).
- Limits: our development numbers were selected on the same folds (23 configurations compared); the hold-out is the unbiased estimate, but it has only 10 subjects and one weak subject (SC456).






*Grading: `CAPSTONE_REPORT_RUBRIC.md` (team, 30 pts) and `INDIVIDUAL_ASSESSMENT.md`
(individual, 10 pts).*
