"""Gradient boosting instead of the RF (RESULTS.md row 19), on the 36-subject set.

The notebook now loads all 68 training subjects, so this script rebuilds the 36-subject
set of row 15 / row 19 on its own: 18 young (0-19 minus hold-out 8, 16) + 18 older.

Same pipeline and folds as row 15 (notebook cells 15, 18, 21, 22 at commit a7ed2a0):
- night cut: 30 min of Wake kept before and after the sleep period;
- 0.3-30 Hz band-pass on EEG + EOG, Welch + spindle + context features (42);
- full 36 -> 10-fold GroupKFold by subject; young 18 -> leave-one-subject-out; seed 0.
Only the classifier changes: the RF inside default_baseline() is swapped for
HistGradientBoostingClassifier (lr 0.1, 100 rounds, 31 leaves, min 20 per leaf,
early stopping off, seed 0), class_weight=None.

Run from the repo root:  python notebooks/run_gb_36_subjects.py
Writes notebooks/gb_per_subject_full.csv and notebooks/gb_per_subject_young.csv."""
import sys, os, warnings
warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, p) for p in ("tracks", "src", "src/bsp")]
os.chdir(os.path.join(ROOT, "notebooks"))
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sleep_edf import SleepEDFTrack
from adapter import Recording, default_baseline
import report as R

YOUNG_SUBJECTS = [0, 1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15, 17, 18, 19]          # aged 25-34
OLDER_SUBJECTS = [22, 23, 25, 27, 30, 31, 33, 35, 41, 49, 50, 53, 55, 60, 65, 67, 70, 77]  # aged 50-89
SUBJECTS = YOUNG_SUBJECTS + OLDER_SUBJECTS
PREPROCESS = {"preprocess": "bandpass", "eeg_band": (0.3, 30.0), "filter_channels": ("eeg", "eog")}
FINAL = {**PREPROCESS, "spindle": True, "context": True}
WAKE_MIN, EPOCH_DURATION = 30, 30


def night_cut(rec, wake_min=WAKE_MIN, epoch_s=EPOCH_DURATION):
    """Same as notebook cell 15: keep 30 min of Wake before the first and after the last sleep epoch."""
    pad = int(wake_min * 60 / epoch_s)
    sleep_idx = np.flatnonzero(rec.labels != "W")
    start = max(0, sleep_idx[0] - pad)
    end = min(len(rec.labels), sleep_idx[-1] + pad + 1)
    meta = {k: v[start:end] if isinstance(v, np.ndarray) and len(v) == len(rec.labels) else v
            for k, v in rec.meta.items()}
    meta["crop"] = (int(start), int(end))
    return Recording(group=rec.group, fs=rec.fs,
                     epochs={ch: sig[start:end] for ch, sig in rec.epochs.items()},
                     labels=rec.labels[start:end], meta=meta)


def gb_model():
    model = default_baseline(seed=0)            # scaler refit inside each fold, as for the RF
    model.set_params(clf=HistGradientBoostingClassifier(
        learning_rate=0.1, max_iter=100, max_leaf_nodes=31, min_samples_leaf=20,
        early_stopping=False, class_weight=None, random_state=0))
    return model


# ---------- data: the 36 subjects only ----------
track = SleepEDFTrack()
recs_all = track.load_cached("data_cache/sleep_edf")
recs_all = [r for r in recs_all if r.group in {f"SC4{s:02d}" for s in SUBJECTS}]
track.assert_no_holdout(recs_all)
recs_young = [r for r in recs_all if r.group in {f"SC4{s:02d}" for s in YOUNG_SUBJECTS}]
print("full :", len(recs_all), "nights |", len({r.group for r in recs_all}), "subjects")
print("young:", len(recs_young), "nights |", len({r.group for r in recs_young}), "subjects")

recs_night_cut = [night_cut(r) for r in recs_all]
recs_young_night_cut = [night_cut(r) for r in recs_young]

# ---------- full 36: 10-fold GroupKFold ----------
X_all, y_all, groups_all = track.build_dataset(recs_night_cut, cfg=FINAL)
rep_all = track.evaluate(X_all, y_all, groups_all, clf=gb_model(), cfg={"cv_max_splits": 10, "seed": 0})
print("FULL  | subjects:", rep_all["n_groups"], "| folds:", len(rep_all["per_fold"]))
R.summarize_report(rep_all, title="Full dataset (36), gradient boosting, 10-fold")
pd.DataFrame(rep_all["per_group"]).to_csv("gb_per_subject_full.csv", index=False)

# ---------- young 18: leave-one-subject-out ----------
X_young, y_young, groups_young = track.build_dataset(recs_young_night_cut, cfg=FINAL)
rep_young = track.evaluate(X_young, y_young, groups_young, clf=gb_model(), cfg={"loso_max_groups": 18, "seed": 0})
print("YOUNG | subjects:", rep_young["n_groups"], "| folds:", len(rep_young["per_fold"]))
R.summarize_report(rep_young, title="Young subset, gradient boosting, 18-fold")
pd.DataFrame(rep_young["per_group"]).to_csv("gb_per_subject_young.csv", index=False)
