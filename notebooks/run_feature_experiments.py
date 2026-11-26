"""Sprint 2 feature experiments (Raquel): same code as the experiment cell in
track_sleep_edf_raquel.ipynb, run as a script. Writes raquel_feature_results.txt/.json.
Run from the repo root:  python notebooks/run_feature_experiments.py
Round 2 (context features):  python notebooks/run_feature_experiments.py round2
Round 3 (cropped nights):     python notebooks/run_feature_experiments.py round3"""
import sys, os, json, time, warnings
warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, p) for p in ("tracks", "src", "src/bsp")]
os.chdir(os.path.join(ROOT, "notebooks"))
from sleep_edf import SleepEDFTrack
from sleep_edf_features import FeatureSleepTrack
from adapter import Recording
from integrity import attach_rails, screen, train_mask_for, summary_line
from sklearn.metrics import recall_score
import numpy as np

YOUNG = [0,1,2,3,4,5,6,7,9,10,11,12,13,14,15,17,18,19]
OLDER = [22,23,25,27,30,31,33,35,41,49,50,53,55,60,65,67,70,77]
SUBJ = YOUNG + OLDER
track = SleepEDFTrack()
recs_all = track.load_cached("data_cache/sleep_edf")
recs_all = [r for r in recs_all if r.group in {f"SC4{s:02d}" for s in SUBJ}]
track.assert_no_holdout(recs_all)
attach_rails(recs_all, "data_cache/sleep_edf")    # integrity check on the raw nights (tracks/integrity.py)
recs_all, bad_nights, _ = screen(recs_all)
recs_young = [r for r in recs_all if r.group in {f"SC4{s:02d}" for s in YOUNG}]

EXPERIMENTS = [
    ("baseline (Welch)",         {}),
    ("switch 1: multitaper",     {"spectral_method": "multitaper"}),
    ("switch 2: periodogram",    {"spectral_method": "periodogram"}),
    ("switch 3: AR (order 16)",  {"spectral_method": "ar"}),
    ("idea 1: spindle features", {"spindle": True}),
    ("idea 2: per-night norm",   {"night_norm": True}),
]
TAG = ""
if "round2" in sys.argv[1:]:
    TAG = "_round2"
    EXPERIMENTS = [
        ("idea 3: context (t-1, t+1)", {"context": True}),
        ("spindle + context",          {"spindle": True, "context": True}),
    ]

# Rafa's night cut (copied from track_sleep_edf.ipynb, commit bd0c5a4): keep 30 min of Wake
# before the first and after the last non-Wake epoch.
WAKE_MIN = 30
EPOCH_DURATION = 30

def night_cut(rec, wake_min=WAKE_MIN, epoch_s=EPOCH_DURATION):
    pad = int(wake_min * 60 / epoch_s)
    sleep_idx = np.flatnonzero(rec.labels != "W")
    first, last = sleep_idx[0], sleep_idx[-1]
    start = max(0, first - pad)
    end = min(len(rec.labels), last + pad + 1)
    # per-epoch meta (the integrity flags) is cropped with the signal
    meta = {k: v[start:end] if isinstance(v, np.ndarray) and len(v) == len(rec.labels) else v
            for k, v in rec.meta.items()}
    meta["crop"] = (int(start), int(end))
    return Recording(group=rec.group, fs=rec.fs,
                     epochs={ch: sig[start:end] for ch, sig in rec.epochs.items()},
                     labels=rec.labels[start:end],
                     meta=meta)

if "round3" in sys.argv[1:]:
    TAG = "_round3"
    recs_all = [night_cut(r) for r in recs_all]
    recs_young = [night_cut(r) for r in recs_young]
    EXPERIMENTS = [
        ("baseline (Welch), cropped",  {}),
        ("spindle + context, cropped", {"spindle": True, "context": True}),
        ("per-night norm, cropped",    {"night_norm": True}),
    ]
DATASETS = [
    ("full 36, 10-fold", recs_all,   {"cv_max_splits": 10, "seed": 0}),
    ("young 18, LOSO",   recs_young, {"loso_max_groups": 18, "seed": 0}),
]
STAGES = ["W", "N1", "N2", "N3", "REM"]
out = open(f"raquel_feature_results{TAG}.txt", "w", encoding="utf-8")
def log(s):
    print(s, flush=True); out.write(s + "\n"); out.flush()
log(f"Raquel feature experiments — run started {time.strftime('%Y-%m-%d %H:%M')} — "
    f"{len(recs_all)} recordings / {len({r.group for r in recs_all})} subjects (young: {len({r.group for r in recs_young})})"
    f" — {sum(len(r.labels) for r in recs_all)} epochs")
log(summary_line(recs_all, bad_nights))
summary = []
ftrack = FeatureSleepTrack()
for dname, drecs, cv in DATASETS:
    mask = train_mask_for(drecs)          # epochs with no signal: out of training, still scored
    for name, feat_cfg in EXPERIMENTS:
        t0 = time.time()
        X, y, g = ftrack.build_dataset(drecs, cfg=feat_cfg)
        r = ftrack.evaluate(X, y, g, cfg={**feat_cfg, **cv}, train_mask=mask)
        rec = recall_score(r["y_true"], r["y_pred"], labels=STAGES, average=None)
        worst = min(r["spread_rows"], key=lambda q: q["cohens_kappa"])
        log(f"{dname} | {name}\n   {r['summary']}\n   macro-F1 {r['macro_f1']:.3f} | balanced acc "
            f"{r['balanced_accuracy']:.3f} | recall " + "  ".join(f"{s} {v:.2f}" for s, v in zip(STAGES, rec))
            + f"\n   worst subject {worst['group']} κ {worst['cohens_kappa']:.3f} | {time.time()-t0:.0f} s")
        summary.append({"dataset": dname, "experiment": name, "cfg": feat_cfg,
                        "summary": r["summary"], "spread": r["spread"]["cohens_kappa"],
                        "macro_f1": r["macro_f1"], "balanced_accuracy": r["balanced_accuracy"],
                        "recall": dict(zip(STAGES, map(float, rec))),
                        "per_subject_kappa": {q["group"]: q["cohens_kappa"] for q in r["spread_rows"]}})
        json.dump(summary, open(f"raquel_feature_results{TAG}.json", "w"), indent=1)
log("ALL DONE " + time.strftime('%Y-%m-%d %H:%M'))
