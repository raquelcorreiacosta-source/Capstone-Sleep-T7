# Feature selection & model experiments — working log (Rafa)

Raw numbers from the harness, copied as each run finishes. Summaries and decisions go into
`tracks/RESULTS.md`; this file is the evidence behind them.

## Fixed setup (identical for every run)

| | |
|---|---|
| Data | night cut (±30 min Wake), 83 800 epochs full / 37 973 young |
| Features | `build_dataset(..., cfg=FINAL)`: S2 band-pass + 11 default + 3 spindle, × 3 context = **42** |
| Model | `default_baseline(seed=0)`: balanced RF, 200 trees (`n_jobs=-1` gives identical results) |
| Folds | full: 36 subjects, 10-fold GroupKFold · young: 18 subjects, LOSO · seed 0 |
| Selection | inside each fold, training subjects only (`evaluate()` → `select_features()`) |
| Reference | RESULTS.md row 15, `rf_cut_s2_spindle_context_per_subject_{full,young}.csv` |

## Planned runs

| ID | Type | Model | Selector & setting | Status |
|---|---|---|---|---|
| A1 | filter | RF | `anova`, k = 21 | full ✅ · young ✅ |
| A2 | embedded | RF | `tree` (median threshold → 21 of 42) | full ✅ · young ✅ |
| A3 | wrapper | RF | RFE, 21 features, step = ?, inner RF = ? | to do |
| B | — | gradient boosting | none | to do |
| C | — | gradient boosting | winner of A1–A3 | to do |

Decision rule for the winner: *to fill in before A2/A3 are run*

## Results — κ (mean, sd, range across subjects)

| Run | Full 36 (10-fold) | Paired vs ref (full) | Young 18 (LOSO) | Paired vs ref (young) | Worst subject (full · young) |
|---|---|---|---|---|---|
| ref: RF, all 42 | 0.692 (sd 0.118, 0.412–0.849) · pooled 0.697 | — | 0.763 (sd 0.093, 0.530–0.851) · pooled 0.764 | — | SC470 0.412 · SC411 0.530 |
| A1: RF + anova k=21 | 0.640 (sd 0.110, 0.438–0.811) · pooled 0.650 | −0.052 (sd 0.058), 6/36 improved | 0.743 (sd 0.107, 0.502–0.855) · pooled 0.742 | −0.020 (sd 0.025), 3/18 improved | SC419 0.438 · SC419 0.502 |
| A2: RF + tree | 0.665 (sd 0.118, 0.462–0.837) · pooled 0.672 | −0.026 (sd 0.038), 7/36 improved | 0.746 (sd 0.101, 0.479–0.852) · pooled 0.746 | −0.018 (sd 0.021), 4/18 improved | SC470 0.462 · SC411 0.479 |
| A3: RF + RFE | | | | | |
| B: GB | | | | | |
| C: GB + winner | | | | | |

## Other metrics (pooled)

| Run | Full: macro-F1 · bal. acc. | Young: macro-F1 · bal. acc. |
|---|---|---|
| ref: RF, all 42 | 0.702 · 0.692 | 0.752 · 0.744 |
| A1: RF + anova k=21 | 0.671 · 0.658 | 0.737 · 0.731 |
| A2: RF + tree | 0.685 · 0.676 | 0.741 · 0.734 |

## Per-class recall (full · young)

| Run | W | N1 | N2 | N3 | REM | REM → N2 |
|---|---|---|---|---|---|---|
| ref: RF, all 42 | 0.91 · 0.87 | 0.25 · 0.28 | 0.86 · 0.90 | 0.74 · 0.84 | 0.70 · 0.82 | 0.17 · 0.10 |
| A1: RF + anova k=21 | 0.88 · 0.84 | 0.23 · 0.28 | 0.85 · 0.88 | 0.75 · 0.84 | 0.59 · 0.81 | 0.29 · 0.10 |
| A2: RF + tree | 0.88 · 0.85 | 0.25 · 0.30 | 0.85 · 0.89 | 0.74 · 0.84 | 0.66 · 0.80 | 0.19 · 0.09 |

## Full runs, paired Δκ vs ref split by age group

| Group (inside the full run) | A1 anova: mean Δκ (sd), worse | A2 tree: mean Δκ (sd), worse |
|---|---|---|
| young (18) | −0.079 (0.045), 18/18 | −0.030 (0.036), 16/18 |
| older (18) | −0.025 (0.058), 12/18 | −0.022 (0.040), 13/18 |

Largest losses (full): SC417 −0.194, SC410 −0.140, SC415 −0.130, SC404 −0.118, SC405 −0.111 (all young).
Same young subjects in the young-only run: mean −0.020; largest SC419 −0.098.

## Features kept

| Run | Kept (or ~kept) | Notes |
|---|---|---|
| A1: anova k=21 | `f_classif` on all of X_all vs X_young (descriptive, not per fold): **18 of 21 identical** | Young-only keeps `spindle_count` (+ `_next`, `_prev`, ranks 9/12/14) → full ranks them 30/34/35, dropped. Full keeps instead `eeg_beta`, `eeg_beta_prev`, `eeg_spec_entropy_prev` (ranks 18–20; young 22–28). `eog_movement` (+prev/next) and `emg_rms` (+prev/next) kept in both (ranks 1–15). Other spindle features (`env_max`, `env_ratio`) dropped in both (ranks 25–42). |

## Notes / reading

### A1 (RF + anova k=21): working explanation — *drafted with Claude (AI), still to verify and rewrite in own words*

**Hypothesis:** in the full run, ANOVA ranks features on mixed young + older training data and
drops `spindle_count`; young subjects lose their main N2-vs-REM cue.

Evidence so far:
1. ANOVA rankings on full vs young data agree on 18/21 features; the only family that changes is
   `spindle_count` (+prev/next): kept on young data (ranks 9/12/14), dropped on full (30/34/35).
2. `eog_movement` and `emg_rms` are kept in both rankings → the REM drop is not from losing them.
3. Full run: REM → N2 confusion 0.17 → 0.29; young subjects −0.079 (18/18 worse) vs older −0.025
   (12/18). Young-only run (where spindle_count is kept): −0.020, REM → N2 unchanged (0.10).

Physiology behind it: spindles mark N2 and are absent in REM, which otherwise looks similar to N2 in
the EEG; spindle density/amplitude decline with age, so pooled with older subjects the
N2-vs-REM difference in `spindle_count` shrinks and its F-score drops. Older subjects lose less
because spindle count helped them less to begin with.

Method point: ANOVA scores features on the average over the whole training population; in a mixed
population it can drop a feature that is strong for one subgroup. RF with all 42 features can still
use it where it works.

Open checks:
- [ ] does REM → N2 confusion in the full run rise mainly in the young subjects?
- [ ] ranking above was fit on all data (descriptive); the runs refit per fold → say "approximately"
