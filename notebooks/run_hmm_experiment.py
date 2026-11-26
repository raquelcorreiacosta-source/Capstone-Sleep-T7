"""HMM smoothing on top of the final RF pipeline (Raquel).

Reference = row 15 of RESULTS.md: night cut + S2 band-pass + spindle + context, balanced RF,
full 36 subjects with 10-fold GroupKFold by subject, young 18 with LOSO.

Step added after the RF: an HMM whose transition matrix is counted from the TRAINING nights
of each fold only (consecutive labels, +1 smoothing). On each test night, Viterbi picks the
most likely stage sequence using the RF probabilities as emission scores. The balanced RF
already treats the classes as equally likely, so its probabilities are used as they are.

Compared on the same folds, same RF, same seed:
  rf       - RF alone (should reproduce row 15)
  mode3    - majority vote over 3 neighbouring epochs (a fixed rule, not learned)
  hmm      - RF + HMM

Two scorings, both from a model trained on cut nights:
  cut      - test nights cut as in training (comparable with row 15)
  whole    - test nights scored in full, as the hold-out is scored (Farhad, email 2),
             and the same predictions scored only inside the sleep +-30 min window.

Data integrity (tracks/integrity.py), on the raw nights before anything else: broken nights
are removed; epochs with no signal (non-finite, flatline, <5 uV, >50% at the sensor rail) are
left out of the RF training and of the transition counts, but every test epoch is scored (in
the HMM such an epoch gets a flat emission, so its stage comes from its neighbours).

Run from the repo root:  python notebooks/run_hmm_experiment.py
Writes notebooks/raquel_hmm_results.txt and .json."""
import sys, os, json, time, warnings
warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, p) for p in ("tracks", "src", "src/bsp")]
os.chdir(os.path.join(ROOT, "notebooks"))
import numpy as np
from scipy.stats import wilcoxon
from sklearn.model_selection import GroupKFold, LeaveOneGroupOut
from sklearn.metrics import cohen_kappa_score, accuracy_score, f1_score, recall_score
from sleep_edf import SleepEDFTrack
from adapter import Recording
from integrity import attach_rails, screen, train_mask, summary_line

YOUNG = [0,1,2,3,4,5,6,7,9,10,11,12,13,14,15,17,18,19]
OLDER = [22,23,25,27,30,31,33,35,41,49,50,53,55,60,65,67,70,77]
STAGES = ["W", "N1", "N2", "N3", "REM"]
SEEDS_FULL = [0, 1, 2]          # seed noise for the full 36
FINAL = {"preprocess": "bandpass", "eeg_band": (0.3, 30.0), "filter_channels": ("eeg", "eog"),
         "spindle": True, "context": True}

# Rafa's night cut (notebooks/track_sleep_edf.ipynb): 30 min of Wake before/after sleep
def crop_bounds(labels, pad=60):
    idx = np.flatnonzero(labels != "W")
    return max(0, idx[0] - pad), min(len(labels), idx[-1] + pad + 1)

def night_cut(rec):
    s, e = crop_bounds(rec.labels)
    meta = {k: v[s:e] if isinstance(v, np.ndarray) and len(v) == len(rec.labels) else v
            for k, v in rec.meta.items()}
    meta["crop"] = (int(s), int(e))
    return Recording(group=rec.group, fs=rec.fs, epochs={c: x[s:e] for c, x in rec.epochs.items()},
                     labels=rec.labels[s:e], meta=meta)

# ---------- smoothing ----------
def transition_matrix(label_seqs, classes, masks=None):
    """Counts consecutive label pairs; with `masks`, a pair counts only if both epochs are usable
    (dropping an epoch from the sequence would invent a transition that never happened)."""
    ix = {c: i for i, c in enumerate(classes)}
    T = np.ones((len(classes), len(classes)))
    for j, lab in enumerate(label_seqs):
        a = np.array([ix[l] for l in lab])
        ok = np.ones(len(a), bool) if masks is None else masks[j]
        both = ok[:-1] & ok[1:]
        np.add.at(T, (a[:-1][both], a[1:][both]), 1)
    return T / T.sum(1, keepdims=True)

def viterbi(P, T, eps=1e-4):
    logE = np.log(np.clip(P, eps, None))
    logT = np.log(T)
    n, k = P.shape
    score = np.log(np.full(k, 1.0 / k)) + logE[0]
    back = np.zeros((n, k), dtype=int)
    for t in range(1, n):
        cand = score[:, None] + logT
        back[t] = cand.argmax(0)
        score = cand.max(0) + logE[t]
    path = np.empty(n, dtype=int)
    path[-1] = score.argmax()
    for t in range(n - 1, 0, -1):
        path[t - 1] = back[t, path[t]]
    return path

def mode_filter(pred_idx, k, w=3):
    h = w // 2
    pad = np.concatenate([pred_idx[:1].repeat(h), pred_idx, pred_idx[-1:].repeat(h)])
    win = np.lib.stride_tricks.sliding_window_view(pad, w)
    counts = np.stack([(win == c).sum(1) for c in range(k)], 1)
    out = counts.argmax(1)
    tie = counts.max(1) < (h + 1)          # no majority: keep the RF prediction
    out[tie] = pred_idx[tie]
    return out

# ---------- data ----------
track = SleepEDFTrack()
recs = track.load_cached("data_cache/sleep_edf")
recs = [r for r in recs if r.group in {f"SC4{s:02d}" for s in YOUNG + OLDER}]
track.assert_no_holdout(recs)
attach_rails(recs, "data_cache/sleep_edf")        # integrity check on the raw nights (tracks/integrity.py)
recs, bad_nights, _ = screen(recs)
out = open("raquel_hmm_results.txt", "w", encoding="utf-8")
def log(s):
    print(s, flush=True); out.write(s + "\n"); out.flush()
log(f"HMM experiment - started {time.strftime('%Y-%m-%d %H:%M')} - {len(recs)} nights, "
    f"{len({r.group for r in recs})} subjects")
log(summary_line(recs, bad_nights))

t0 = time.time()
nights = []
for r in recs:
    s, e = crop_bounds(r.labels)
    Xw, yw, _ = track.build_dataset([r], cfg=FINAL)            # whole night
    Xc, yc, _ = track.build_dataset([night_cut(r)], cfg=FINAL)  # cut night (as in training)
    assert len(yw) == len(r.labels) and len(yc) == e - s
    ok = train_mask(r)                                          # False = no signal: not for training
    nights.append(dict(group=r.group, Xw=Xw, yw=np.asarray(yw), Xc=Xc, yc=np.asarray(yc), win=(s, e),
                       okw=ok, okc=ok[s:e]))
log(f"features built in {time.time()-t0:.0f} s ({nights[0]['Xc'].shape[1]} features)")

def panel(y_true, y_pred, groups):
    y_true, y_pred, groups = map(np.asarray, (y_true, y_pred, groups))
    subj = {g: cohen_kappa_score(y_true[groups == g], y_pred[groups == g]) for g in sorted(set(groups))}
    k = np.array(list(subj.values()))
    rec = recall_score(y_true, y_pred, labels=STAGES, average=None)
    f1 = f1_score(y_true, y_pred, labels=STAGES, average=None)
    return dict(kappa_mean=k.mean(), kappa_sd=k.std(ddof=1), kappa_min=k.min(), kappa_max=k.max(),
                kappa_pooled=cohen_kappa_score(y_true, y_pred), acc=accuracy_score(y_true, y_pred),
                macro_f1=f1_score(y_true, y_pred, labels=STAGES, average="macro"),
                recall=dict(zip(STAGES, map(float, rec))), f1=dict(zip(STAGES, map(float, f1))),
                per_subject=subj)

def run(subjects, cv, seed):
    ns = [n for n in nights if n["group"] in {f"SC4{s:02d}" for s in subjects}]
    # folds exactly as evaluate() builds them on the concatenated cut dataset
    groups_c = np.concatenate([[n["group"]] * len(n["yc"]) for n in ns])
    Xc_all = np.vstack([n["Xc"] for n in ns])
    splitter = LeaveOneGroupOut() if cv == "loso" else GroupKFold(n_splits=10)
    res = {}  # (scoring, method) -> lists
    def add(key, yt, yp, g):
        d = res.setdefault(key, ([], [], []))
        d[0].extend(yt); d[1].extend(yp); d[2].extend([g] * len(yt))
    for tr, te in splitter.split(Xc_all, groups_c, groups_c):
        test_g = set(groups_c[te]); train = [n for n in ns if n["group"] not in test_g]
        test = [n for n in ns if n["group"] in test_g]
        assert not test_g & {n["group"] for n in train}
        clf = track._baseline(track._cfg({"seed": seed}))
        clf.set_params(clf__n_jobs=-1)
        clf.fit(np.vstack([n["Xc"][n["okc"]] for n in train]),
                np.concatenate([n["yc"][n["okc"]] for n in train]))
        classes = list(clf.classes_)
        T = transition_matrix([n["yc"] for n in train], classes,
                              [n["okc"] for n in train])                     # training nights only
        for n in test:
            for scoring, X, y, ok in (("cut", n["Xc"], n["yc"], n["okc"]),
                                      ("whole", n["Xw"], n["yw"], n["okw"])):
                P = clf.predict_proba(X)
                p_rf = P.argmax(1)
                E = P.copy()
                E[~ok] = 1.0 / len(classes)    # no signal = no evidence: Viterbi bridges from the neighbours
                preds = {"rf": p_rf, "mode3": mode_filter(p_rf, len(classes)), "hmm": viterbi(E, T)}
                for m, pi in preds.items():
                    lab = np.array(classes)[pi]
                    add((scoring, m), y, lab, n["group"])
                    if scoring == "whole":
                        s, e = n["win"]
                        add(("whole->window", m), y[s:e], lab[s:e], n["group"])
    return {k: panel(*v) for k, v in res.items()}

def fmt(p):
    return (f"kappa {p['kappa_mean']:.3f} (sd {p['kappa_sd']:.3f}, {p['kappa_min']:.3f}-{p['kappa_max']:.3f})"
            f" | pooled {p['kappa_pooled']:.3f} | acc {p['acc']:.3f} | macro-F1 {p['macro_f1']:.3f}"
            f" | N1 recall {p['recall']['N1']:.2f} F1 {p['f1']['N1']:.2f}")

summary = []
RUNS = [("full 36, 10-fold", YOUNG + OLDER, "gkf", s) for s in SEEDS_FULL] + \
       [("young 18, LOSO", YOUNG, "loso", 0)]
for dname, subj, cv, seed in RUNS:
    t0 = time.time()
    R = run(subj, cv, seed)
    log(f"\n=== {dname} | seed {seed} | {time.time()-t0:.0f} s")
    for scoring in ("cut", "whole", "whole->window"):
        base = R[(scoring, "rf")]
        for m in ("rf", "mode3", "hmm"):
            p = R[(scoring, m)]
            line = f"  {scoring:13s} {m:5s} {fmt(p)}"
            if m != "rf":
                a = np.array([base["per_subject"][g] for g in sorted(base["per_subject"])])
                b = np.array([p["per_subject"][g] for g in sorted(p["per_subject"])])
                line += (f"\n{'':20s}vs rf: {np.mean(b-a):+.3f}, {int((b>a).sum())}/{len(a)} subjects better,"
                         f" Wilcoxon p = {wilcoxon(b, a).pvalue:.2g}")
            log(line)
            summary.append({"dataset": dname, "seed": seed, "scoring": scoring, "method": m,
                            **{k: v for k, v in p.items()}})
    json.dump(summary, open("raquel_hmm_results.json", "w"), indent=1, default=float)

full_rf = [s["kappa_mean"] for s in summary if s["dataset"].startswith("full") and s["scoring"] == "cut" and s["method"] == "rf"]
log(f"\nseed noise (full, cut, RF alone, seeds {SEEDS_FULL}): kappa {np.round(full_rf, 3).tolist()}"
    f" -> range {max(full_rf)-min(full_rf):.3f}")
log("ALL DONE " + time.strftime('%Y-%m-%d %H:%M'))
