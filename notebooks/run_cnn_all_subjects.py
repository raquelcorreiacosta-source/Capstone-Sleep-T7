"""1-D CNN on all 68 training subjects (RESULTS.md row 24).

Rafaela's copy of Raquel's run_cnn_experiment.py (row 22). The only differences are the data and what it is compared with.
Her run used the 36-subject set and compared the CNN with the results saved by her HMM
experiment (raquel_hmm_results.json). This one uses
all 68 training subjects and compares the CNN with the RF on the same 68 subjects (row 23,
rf_all_subjects_per_subject_full.csv). 

The data and the folds match the RF of row 23, so the two can be compared subject by subject:
- 68 subjects, 10-fold GroupKFold by subject, folds built on the cut nights exactly as
  evaluate() builds them;
- training on the cut nights (sleep plus 30 min of Wake before and after), with the same
  0.3-30 Hz band-pass on EEG and EOG as the RF pipeline;
- scoring twice: on the cut test nights (comparable with the RF rows) and on the whole test
  nights, which is how the hold-out will be scored (same approach as run_hmm_experiment.py).

What the network sees: for each 30-s epoch, the raw EEG, EOG and EMG of that epoch and of the
epochs before and after it (3 channels x 9000 samples). This is the same "neighbouring
epochs" idea as the RF's context features. Each channel is scaled per night with that night's
median and IQR, so no other recording and no labels are used for the scaling.

The model: 4 convolution blocks, a global average and a 5-class output, about 87 000 weights
in total. To handle the class imbalance, the loss weights each stage by 1 / its frequency in
the training fold, the same "balanced" choice as the RF. Training length is fixed at 8 passes
(Adam, lr 1e-3, batch 256) with no early stopping, so nothing is ever chosen on the test
fold. Seed 0.

Requirements: PyTorch, which is not in requirements-lock.txt yet (CPU build, tested with 2.15.0):
  python -m pip install torch --index-url https://download.pytorch.org/whl/cpu


Run from the repo root:  python notebooks/run_cnn_all_subjects.py
Writes notebooks/cnn_all_subjects_results.txt / .json and the per-epoch predictions (.npz)."""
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

YOUNG = [0,1,2,3,4,5,6,7,9,10,11,12,13,14,15,17,18,19]
OLDER = [22,23,25,27,30,31,33,35,41,49,50,53,55,60,65,67,70,77]
STAGES = ["W", "N1", "N2", "N3", "REM"]
SEED, N_PASSES, BATCH, LR = 0, 8, 256, 1e-3
PRE = {"preprocess": "bandpass", "eeg_band": (0.3, 30.0), "filter_channels": ("eeg", "eog")}
# RF on the same 68 subjects and folds (RESULTS.md row 21, notebook cell 21) - per-subject kappa for the paired test
RF_CSV = "rf_all_subjects_per_subject_full.csv"

def crop_bounds(labels, pad=60):
    idx = np.flatnonzero(labels != "W")
    return max(0, idx[0] - pad), min(len(labels), idx[-1] + pad + 1)

torch.manual_seed(SEED); np.random.seed(SEED)
torch.set_num_threads(os.cpu_count())
out = open("cnn_all_subjects_results.txt", "w", encoding="utf-8")
def log(s):
    print(s, flush=True); out.write(s + "\n"); out.flush()

# ---------- data ----------
track = SleepEDFTrack()
recs = track.load_cached("data_cache/sleep_edf")       # all training subjects in the cache (68)
track.assert_no_holdout(recs)
cfg = track._cfg(PRE)
lab_ix = {s: i for i, s in enumerate(STAGES)}
nights = []
t0 = time.time()
for r in recs:
    p = track.preprocess(r, cfg)
    X = np.stack([p.epochs[c] for c in ("eeg", "eog", "emg")], 1).astype(np.float32)   # (n, 3, 3000)
    med = np.median(X, axis=(0, 2), keepdims=True)
    iqr = np.subtract(*np.percentile(X, [75, 25], axis=(0, 2), keepdims=True)) + 1e-6
    X = np.clip((X - med) / iqr, -20, 20).astype(np.float32)
    y = np.array([lab_ix[l] for l in r.labels])
    nights.append(dict(group=r.group, X=torch.from_numpy(X), y=y, win=crop_bounds(r.labels)))
log(f"CNN experiment - started {time.strftime('%Y-%m-%d %H:%M')} - {len(nights)} nights, "
    f"{len({n['group'] for n in nights})} subjects - signals ready in {time.time()-t0:.0f} s")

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
    # training samples = (night, epoch) inside each training night's cut window
    samples = np.concatenate([np.stack([np.full(n["win"][1] - n["win"][0], j),
                                        np.arange(*n["win"])], 1) for j, n in enumerate(train)])
    ytr = np.concatenate([n["y"][slice(*n["win"])] for n in train])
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
    np.savez_compressed("cnn_all_subjects_predictions.npz",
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
if os.path.exists(RF_CSV):
    import pandas as pd
    rf_csv = pd.read_csv(RF_CSV)
    # pooled acc / macro-F1 / recall copied from the cell-21 output (68 subjects, cut nights)
    rf["cut"] = {"per_subject": dict(zip(rf_csv["group"], rf_csv["cohens_kappa"])),
                 "kappa_mean": rf_csv["cohens_kappa"].mean(), "kappa_sd": rf_csv["cohens_kappa"].std(),
                 "acc": 0.769, "macro_f1": 0.680,
                 "recall": {"W": 0.91, "N1": 0.22, "N2": 0.86, "N3": 0.72, "REM": 0.63}}
    # no 68-subject RF result on whole nights, so only the cut comparison is printed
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
json.dump(summary, open("cnn_all_subjects_results.json", "w"), indent=1, default=float)
log("ALL DONE " + time.strftime('%Y-%m-%d %H:%M'))
