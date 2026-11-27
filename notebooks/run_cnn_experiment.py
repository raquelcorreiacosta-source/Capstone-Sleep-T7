"""Neural-network experiment (Raquel): a small 1-D CNN on the raw signals, as an
alternative to the hand-made features + RF.

Same data and folds as the final RF pipeline (row 15 of RESULTS.md):
- 36 subjects, 10-fold GroupKFold by subject, built on the cut nights exactly as evaluate();
- trained on cut nights (30 min of Wake before/after sleep), S2 band-pass 0.3-30 Hz on EEG + EOG;
- scored on the cut test nights (comparable with row 15) and on the whole test nights
  (how the hold-out is scored), as in run_hmm_experiment.py.

Input per 30-s epoch: EEG, EOG, EMG (3 channels x 3000 samples) of the epoch and of its two
neighbours (t-1, t, t+1 -> 3 x 9000), the same context idea as the RF features. Each channel is
robust-scaled per night (median / IQR of that night only: no other recording, no labels).

Data integrity (tracks/integrity.py), on the raw nights before anything else: broken nights
are removed; epochs with no signal (non-finite, flatline, <5 uV, >50% at the sensor rail) are
not training samples and do not enter the night's median / IQR, but every test epoch is scored.

Network: 4 convolution blocks -> global average -> 5 classes, about 87 000 weights.
Class imbalance: cross-entropy weighted by 1/class frequency of the training fold (the
same "balanced" choice as the RF). Fixed training length (8 passes, Adam, lr 1e-3, batch 256):
no early stopping, so the test fold is never used to pick anything. Seed 0.

Needs PyTorch, which is NOT in requirements-lock.txt (CPU build, tested with 2.15.0):
  python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
Runtime on an 8-core laptop CPU: about 1 h 40 min (10 folds x 8 passes).

Run from the repo root:  python notebooks/run_cnn_experiment.py
Writes notebooks/raquel_cnn_results.txt / .json and the per-epoch predictions (.npz)."""
import sys, os, json, time, warnings
warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, p) for p in ("tracks", "src", "src/bsp")]
os.chdir(os.path.join(ROOT, "notebooks"))
import numpy as np
import torch, torch.nn as nn
from scipy.stats import wilcoxon
from sklearn.model_selection import GroupKFold
from sklearn.metrics import cohen_kappa_score, accuracy_score, f1_score, recall_score
from sleep_edf import SleepEDFTrack
from integrity import attach_rails, screen, train_mask, summary_line

YOUNG = [0,1,2,3,4,5,6,7,9,10,11,12,13,14,15,17,18,19]
OLDER = [22,23,25,27,30,31,33,35,41,49,50,53,55,60,65,67,70,77]
STAGES = ["W", "N1", "N2", "N3", "REM"]
SEED, N_PASSES, BATCH, LR = 0, 8, 256, 1e-3
PRE = {"preprocess": "bandpass", "eeg_band": (0.3, 30.0), "filter_channels": ("eeg", "eog")}
# RF alone on the same folds (raquel_hmm_results.txt, seed 0) - per-subject kappa for the paired test
RF_JSON = "raquel_hmm_results.json"

def crop_bounds(labels, pad=60):
    idx = np.flatnonzero(labels != "W")
    return max(0, idx[0] - pad), min(len(labels), idx[-1] + pad + 1)

torch.manual_seed(SEED); np.random.seed(SEED)
torch.set_num_threads(os.cpu_count())
out = open("raquel_cnn_results.txt", "w", encoding="utf-8")
def log(s):
    print(s, flush=True); out.write(s + "\n"); out.flush()

# ---------- data ----------
track = SleepEDFTrack()
recs = track.load_cached("data_cache/sleep_edf")
recs = [r for r in recs if r.group in {f"SC4{s:02d}" for s in YOUNG + OLDER}]
track.assert_no_holdout(recs)
attach_rails(recs, "data_cache/sleep_edf")        # integrity check on the raw nights
recs, bad_nights, _ = screen(recs)
cfg = track._cfg(PRE)
lab_ix = {s: i for i, s in enumerate(STAGES)}
nights = []
t0 = time.time()
for r in recs:
    ok = train_mask(r)                                 # False = no signal: not a training sample
    p = track.preprocess(r, cfg)
    X = np.stack([p.epochs[c] for c in ("eeg", "eog", "emg")], 1).astype(np.float32)   # (n, 3, 3000)
    ref = X[ok] if ok.any() else X                     # dead epochs do not set the night's scale
    med = np.median(ref, axis=(0, 2), keepdims=True)
    iqr = np.subtract(*np.percentile(ref, [75, 25], axis=(0, 2), keepdims=True)) + 1e-6
    X = np.clip((X - med) / iqr, -20, 20).astype(np.float32)
    y = np.array([lab_ix[l] for l in r.labels])
    nights.append(dict(group=r.group, X=torch.from_numpy(X), y=y, win=crop_bounds(r.labels), ok=ok))
log(f"CNN experiment - started {time.strftime('%Y-%m-%d %H:%M')} - {len(nights)} nights, "
    f"{len({n['group'] for n in nights})} subjects - signals ready in {time.time()-t0:.0f} s")
log(summary_line(recs, bad_nights))

def batch_x(night, idx):
    """t-1, t, t+1 epochs side by side -> (B, 3, 9000); the night's edges repeat the epoch."""
    n = len(night["y"])
    parts = [night["X"][np.clip(idx + d, 0, n - 1)] for d in (-1, 0, 1)]
    return torch.cat(parts, dim=2)

def blk(i, o, k, s=1):
    return nn.Sequential(nn.Conv1d(i, o, k, s, padding=k // 2, bias=False), nn.BatchNorm1d(o), nn.ReLU())

def make_net():
    return nn.Sequential(blk(3, 32, 50, 6), nn.MaxPool1d(8), nn.Dropout(0.3),
                         blk(32, 64, 8), blk(64, 64, 8), blk(64, 64, 8), nn.MaxPool1d(4),
                         nn.AdaptiveAvgPool1d(1), nn.Flatten(), nn.Dropout(0.3), nn.Linear(64, 5))

@torch.no_grad()
def predict(net, night):
    net.eval()
    idx = np.arange(len(night["y"]))
    return np.concatenate([net(batch_x(night, idx[i:i + 1024])).argmax(1).numpy()
                           for i in range(0, len(idx), 1024)])

# folds exactly as evaluate() builds them on the concatenated cut dataset
groups_c = np.concatenate([[n["group"]] * (n["win"][1] - n["win"][0]) for n in nights])
folds = list(GroupKFold(n_splits=10).split(groups_c, groups_c, groups_c))
res = {k: ([], [], []) for k in ("cut", "whole")}
for k, (tr, te) in enumerate(folds):
    t0 = time.time()
    test_g = set(groups_c[te])
    train = [n for n in nights if n["group"] not in test_g]
    test = [n for n in nights if n["group"] in test_g]
    assert not test_g & {n["group"] for n in train}
    # training samples = (night, epoch) inside each training night's cut window, usable epochs only
    samples, ytr = [], []
    for j, n in enumerate(train):
        ix = np.arange(*n["win"])
        ix = ix[n["ok"][ix]]
        samples.append(np.stack([np.full(len(ix), j), ix], 1)); ytr.append(n["y"][ix])
    samples, ytr = np.concatenate(samples), np.concatenate(ytr)
    w = len(ytr) / (5 * np.bincount(ytr, minlength=5))
    lossf = nn.CrossEntropyLoss(weight=torch.tensor(w, dtype=torch.float32))
    torch.manual_seed(SEED + k)
    net = make_net(); opt = torch.optim.Adam(net.parameters(), LR, weight_decay=1e-4)
    rng = np.random.default_rng(SEED + k)
    for ep in range(N_PASSES):
        net.train(); order = rng.permutation(len(samples)); tot = 0.0
        for b in range(0, len(order), BATCH):
            s = samples[order[b:b + BATCH]]
            xb = torch.cat([batch_x(train[j], s[s[:, 0] == j, 1]) for j in np.unique(s[:, 0])])
            yb = torch.from_numpy(np.concatenate([train[j]["y"][s[s[:, 0] == j, 1]] for j in np.unique(s[:, 0])]))
            opt.zero_grad(); loss = lossf(net(xb), yb); loss.backward(); opt.step()
            tot += loss.item() * len(yb)
        print(f"  fold {k} pass {ep} loss {tot/len(order):.3f}", flush=True)
    for n in test:
        p = predict(net, n)
        s, e = n["win"]
        for key, (yt, yp) in (("cut", (n["y"][s:e], p[s:e])), ("whole", (n["y"], p))):
            res[key][0].extend(yt); res[key][1].extend(yp); res[key][2].extend([n["group"]] * len(yt))
    log(f"fold {k}: test {sorted(test_g)} | {len(ytr)} training epochs | {time.time()-t0:.0f} s")
    np.savez_compressed("raquel_cnn_predictions.npz",
                        **{f"{key}_{i}": np.asarray(v) for key, vs in res.items() for i, v in enumerate(vs)})

def panel(yt, yp, g):
    yt, yp, g = np.array(STAGES)[yt], np.array(STAGES)[yp], np.asarray(g)
    subj = {s: cohen_kappa_score(yt[g == s], yp[g == s]) for s in sorted(set(g))}
    k = np.array(list(subj.values()))
    return dict(kappa_mean=k.mean(), kappa_sd=k.std(ddof=1), kappa_min=k.min(), kappa_max=k.max(),
                kappa_pooled=cohen_kappa_score(yt, yp), acc=accuracy_score(yt, yp),
                macro_f1=f1_score(yt, yp, labels=STAGES, average="macro"),
                recall=dict(zip(STAGES, map(float, recall_score(yt, yp, labels=STAGES, average=None)))),
                per_subject=subj)

rf = {}
if os.path.exists(RF_JSON):
    for row in json.load(open(RF_JSON)):
        if row["dataset"].startswith("full") and row["seed"] == 0 and row["method"] == "rf":
            rf[row["scoring"]] = row
summary = {}
for key in ("cut", "whole"):
    p = panel(*res[key]); summary[key] = p
    log(f"\nCNN, {key} test nights: kappa {p['kappa_mean']:.3f} (sd {p['kappa_sd']:.3f}, "
        f"{p['kappa_min']:.3f}-{p['kappa_max']:.3f}) | pooled {p['kappa_pooled']:.3f} | acc {p['acc']:.3f} | "
        f"macro-F1 {p['macro_f1']:.3f} | recall " + "  ".join(f"{s} {v:.2f}" for s, v in p["recall"].items()))
    if key in rf:
        r = rf[key]; gs = sorted(p["per_subject"])
        a = np.array([r["per_subject"][s] for s in gs]); b = np.array([p["per_subject"][s] for s in gs])
        log(f"RF,  {key} test nights: kappa {r['kappa_mean']:.3f} (sd {r['kappa_sd']:.3f}) | acc {r['acc']:.3f} | "
            f"macro-F1 {r['macro_f1']:.3f} | recall " + "  ".join(f"{s} {v:.2f}" for s, v in r["recall"].items()))
        young = [s for s in gs if int(s[3:]) < 20]
        dy = np.mean([p["per_subject"][s] - r["per_subject"][s] for s in young])
        do = np.mean([p["per_subject"][s] - r["per_subject"][s] for s in gs if s not in young])
        log(f"CNN vs RF: {np.mean(b-a):+.3f}, {int((b>a).sum())}/{len(gs)} subjects better, "
            f"Wilcoxon p = {wilcoxon(b, a).pvalue:.2g} | young {dy:+.3f}, older {do:+.3f}")
json.dump(summary, open("raquel_cnn_results.json", "w"), indent=1, default=float)
log("ALL DONE " + time.strftime('%Y-%m-%d %H:%M'))
