"""CNN + BiLSTM sequence model (book §14.5) on ALL 68 training subjects - run B.

Same data, preprocessing, per-night scaling and 10 GroupKFold folds as run A
(run_cnn_all_subjects.py, Raquel's CNN). What changes is set in SETTINGS below:
- each 30-s epoch goes through the same 4 convolution blocks ON ITS OWN (3 x 3000 samples),
  giving 64 numbers per epoch; a bidirectional LSTM then reads sequences of SEQ_LEN epochs
  (20 = 10 min) and labels every epoch in the sequence. Context comes from the LSTM,
  so the t-1 / t+1 gluing of run A is gone;
- class weights: sqrt(1/frequency) or 1/frequency (WEIGHTS);
- training length: up to MAX_PASSES passes with early stopping on N_VAL subjects taken
  from the TRAINING side of each fold (the test fold is never looked at), or a fixed
  number of passes (EARLY_STOP = False).
Test nights are scored with overlapping windows of SEQ_LEN epochs every TEST_STRIDE epochs;
an epoch covered by two windows gets the average of the two probability vectors.

Two steps, from the repo root:
  python notebooks/run_cnn_lstm_all_subjects.py --prepare   # once: per-night float32 files
  python notebooks/run_cnn_lstm_all_subjects.py --smoke     # 1 fold, 1 pass, timed
  python notebooks/run_cnn_lstm_all_subjects.py             # full run, 10 folds
--prepare loads the cached recordings once, band-passes and scales every night exactly as
run A, and writes one .npy per night to notebooks/data_cache/cnn_npy (about 13 GB, ignored
by git). Training then reads the nights from disk (memory-mapped) instead of holding all of
them in RAM.

Writes notebooks/<NAME>_results.txt / .json, <NAME>_predictions.npz (labels, predictions and
probabilities per epoch) and the trained network of every fold in cnn_lstm_models/<NAME>/."""
import sys, os, json, time, re, copy, argparse, warnings
warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, p) for p in ("tracks", "src", "src/bsp")]
os.chdir(os.path.join(ROOT, "notebooks"))
import numpy as np
import torch, torch.nn as nn
from scipy.stats import wilcoxon
from sklearn.model_selection import GroupKFold
from sklearn.metrics import cohen_kappa_score, accuracy_score, f1_score, recall_score

# ---------------- SETTINGS (the decisions of run B) ----------------
SEED = 0
SEQ_LEN = 20          # epochs per sequence: 20 x 30 s = 10 min of context
HIDDEN = 128          # LSTM units per direction (output per epoch = 2 x HIDDEN)
WEIGHTS = "sqrt"      # "sqrt" = sqrt(1/frequency); "inv" = 1/frequency as in run A
MAX_PASSES = 15       # upper limit on passes through the training data
EARLY_STOP = True     # False -> always MAX_PASSES passes, no validation subjects
N_VAL = 3             # validation subjects per fold (taken from the training side)
PATIENCE = 3          # stop after this many passes without a better validation loss
BATCH_SEQ = 16        # sequences per batch (16 x 20 = 320 epochs)
LR, WD = 1e-3, 1e-4   # Adam, as run A
CLIP = 5.0            # gradient-norm clipping, standard for LSTMs
TEST_STRIDE = 10      # test windows start every 10 epochs (each epoch seen by 1-2 windows)
# -------------------------------------------------------------------

ap = argparse.ArgumentParser()
ap.add_argument("--prepare", action="store_true", help="write the per-night .npy files and exit")
ap.add_argument("--smoke", action="store_true", help="fold 0 only, 1 pass, to time the run")
args = ap.parse_args()
if args.smoke:
    MAX_PASSES = 1

STAGES = ["W", "N1", "N2", "N3", "REM"]
PRE = {"preprocess": "bandpass", "eeg_band": (0.3, 30.0), "filter_channels": ("eeg", "eog")}
NPY = "data_cache/cnn_npy"
RF_CSV = "rf_all_subjects_per_subject_full.csv"          # RESULTS.md row 21
A_JSON, A_TXT = "cnn_all_subjects_results.json", "cnn_all_subjects_results.txt"   # run A
NAME = f"cnn_lstm_{WEIGHTS}_{'es' if EARLY_STOP else 'fixed'}{MAX_PASSES}" + ("_smoke" if args.smoke else "")

def crop_bounds(labels, pad=60):
    idx = np.flatnonzero(labels != "W")
    return max(0, idx[0] - pad), min(len(labels), idx[-1] + pad + 1)

# ---------- step 1: per-night files (identical preprocessing and scaling to run A) ----------
if args.prepare:
    from sleep_edf import SleepEDFTrack
    track = SleepEDFTrack()
    recs = track.load_cached("data_cache/sleep_edf")
    track.assert_no_holdout(recs)
    cfg = track._cfg(PRE)
    lab_ix = {s: i for i, s in enumerate(STAGES)}
    os.makedirs(NPY, exist_ok=True)
    manifest, t0 = [], time.time()
    for i, r in enumerate(recs):
        p = track.preprocess(r, cfg)
        X = np.stack([p.epochs[c] for c in ("eeg", "eog", "emg")], 1).astype(np.float32)
        med = np.median(X, axis=(0, 2), keepdims=True)
        iqr = np.subtract(*np.percentile(X, [75, 25], axis=(0, 2), keepdims=True)) + 1e-6
        X = np.clip((X - med) / iqr, -20, 20).astype(np.float32)
        np.save(f"{NPY}/{i:03d}.npy", X)
        manifest.append(dict(file=f"{i:03d}.npy", group=r.group, record=r.meta.get("record", ""),
                             y=[lab_ix[l] for l in r.labels], win=[int(v) for v in crop_bounds(r.labels)]))
        recs[i] = None                                  # free this night's raw data
    json.dump(manifest, open(f"{NPY}/manifest.json", "w"))
    print(f"wrote {len(manifest)} nights to {NPY} in {time.time()-t0:.0f} s")
    sys.exit()

# ---------- step 2: train and test ----------
assert os.path.exists(f"{NPY}/manifest.json"), "run once with --prepare first"
torch.manual_seed(SEED); np.random.seed(SEED)
torch.set_num_threads(os.cpu_count())
out = open(f"{NAME}_results.txt", "w", encoding="utf-8")
def log(s):
    print(s, flush=True); out.write(s + "\n"); out.flush()

manifest = json.load(open(f"{NPY}/manifest.json"))
nights = [dict(group=m["group"], record=m["record"], y=np.array(m["y"]), win=tuple(m["win"]),
               X=np.load(f"{NPY}/{m['file']}", mmap_mode="r")) for m in manifest]
log(f"{NAME} - started {time.strftime('%Y-%m-%d %H:%M')} - {len(nights)} nights, "
    f"{len({n['group'] for n in nights})} subjects")
log(f"settings: SEQ_LEN {SEQ_LEN}, HIDDEN {HIDDEN}, WEIGHTS {WEIGHTS}, MAX_PASSES {MAX_PASSES}, "
    f"EARLY_STOP {EARLY_STOP} (N_VAL {N_VAL}, PATIENCE {PATIENCE}), BATCH_SEQ {BATCH_SEQ}, "
    f"LR {LR}, WD {WD}, CLIP {CLIP}, TEST_STRIDE {TEST_STRIDE}, seed {SEED}")

# folds exactly as run A (and evaluate()) build them on the concatenated cut nights
groups_c = np.concatenate([[n["group"]] * (n["win"][1] - n["win"][0]) for n in nights])
folds = list(GroupKFold(n_splits=10).split(groups_c, groups_c, groups_c))
if os.path.exists(A_TXT):                     # guard: same test subjects per fold as run A
    prev = [sorted(re.findall(r"SC4\d\d", l)) for l in open(A_TXT) if l.startswith("fold ")]
    now = [sorted(set(groups_c[te])) for _, te in folds]
    assert prev == now[:len(prev)], "folds differ from run A"
    log(f"folds checked: identical to run A ({len(prev)} folds)")

# ---------- model ----------
def blk(i, o, k, s=1):
    return nn.Sequential(nn.Conv1d(i, o, k, s, padding=k // 2, bias=False), nn.BatchNorm1d(o), nn.ReLU())

class SeqNet(nn.Module):
    def __init__(self):
        super().__init__()
        # encoder = run A's network up to the global average (64 numbers per epoch)
        self.enc = nn.Sequential(blk(3, 32, 50, 6), nn.MaxPool1d(8), nn.Dropout(0.3),
                                 blk(32, 64, 8), blk(64, 64, 8), blk(64, 64, 8), nn.MaxPool1d(4),
                                 nn.AdaptiveAvgPool1d(1), nn.Flatten())
        self.drop = nn.Dropout(0.3)
        self.lstm = nn.LSTM(64, HIDDEN, batch_first=True, bidirectional=True)
        self.out = nn.Linear(2 * HIDDEN, 5)
    def head(self, f):                        # f: (B, L, 64) -> (B, L, 5)
        h, _ = self.lstm(self.drop(f))
        return self.out(self.drop(h))
    def forward(self, x):                     # x: (B, L, 3, 3000)
        B, L = x.shape[:2]
        f = self.enc(x.reshape(B * L, 3, x.shape[-1])).reshape(B, L, 64)
        return self.head(f)

def make_sequences(train, rng):
    """Non-overlapping SEQ_LEN-epoch sequences inside each training night's cut window,
    with a random start offset per night and pass, so the cut points move every pass."""
    seqs = []
    for j, n in enumerate(train):
        s, e = n["win"]
        for st in range(s + int(rng.integers(SEQ_LEN)), e - SEQ_LEN + 1, SEQ_LEN):
            seqs.append((j, st))
    return np.array(seqs)

@torch.no_grad()
def predict_proba(net, night):
    """Probabilities for every epoch of a whole night: encode each epoch once, then run the
    BiLSTM over windows of SEQ_LEN epochs every TEST_STRIDE epochs and average overlaps."""
    net.eval()
    X, n = night["X"], len(night["y"])
    f = torch.cat([net.enc(torch.from_numpy(np.ascontiguousarray(X[i:i + 512])))
                   for i in range(0, n, 512)])
    starts = list(range(0, n - SEQ_LEN + 1, TEST_STRIDE))
    if starts[-1] != n - SEQ_LEN:
        starts.append(n - SEQ_LEN)
    P, C = torch.zeros(n, 5), torch.zeros(n, 1)
    for b in range(0, len(starts), 256):
        st = starts[b:b + 256]
        p = torch.softmax(net.head(torch.stack([f[s:s + SEQ_LEN] for s in st])), -1)
        for s, pp in zip(st, p):
            P[s:s + SEQ_LEN] += pp; C[s:s + SEQ_LEN] += 1
    return (P / C).numpy()

def val_loss(net, val, w):
    """Weighted cross-entropy on the validation subjects' cut windows (same loss as training)."""
    num = den = 0.0
    for n in val:
        s, e = n["win"]
        p = predict_proba(net, n)[s:e]; y = n["y"][s:e]
        num += -(w[y] * np.log(p[np.arange(len(y)), y] + 1e-9)).sum(); den += w[y].sum()
    return num / den

# ---------- folds ----------
os.makedirs(f"cnn_lstm_models/{NAME}", exist_ok=True)
res = {k: dict(y=[], pred=[], group=[], proba=[]) for k in ("cut", "whole")}
for k, (tr, te) in enumerate(folds):
    if args.smoke and k > 0:
        break
    t0 = time.time()
    rng = np.random.default_rng(SEED + k)
    test_g = {str(g) for g in groups_c[te]}
    train_g = sorted({n["group"] for n in nights} - test_g)
    val_g = {str(g) for g in rng.choice(train_g, N_VAL, replace=False)} if EARLY_STOP else set()
    train = [n for n in nights if n["group"] in set(train_g) - val_g]
    val = [n for n in nights if n["group"] in val_g]
    test = [n for n in nights if n["group"] in test_g]
    assert not test_g & {n["group"] for n in train + val} and not val_g & {n["group"] for n in train}

    ytr = np.concatenate([n["y"][slice(*n["win"])] for n in train])
    w = len(ytr) / (5 * np.bincount(ytr, minlength=5))
    if WEIGHTS == "sqrt":
        w = w ** 0.5
    lossf = nn.CrossEntropyLoss(weight=torch.tensor(w, dtype=torch.float32))
    log(f"fold {k}: test {sorted(test_g)} | val {sorted(val_g)} | {len(ytr)} training epochs | "
        f"weights " + " ".join(f"{s} {v:.2f}" for s, v in zip(STAGES, w)))

    torch.manual_seed(SEED + k)
    net = SeqNet()
    opt = torch.optim.Adam(net.parameters(), LR, weight_decay=WD)
    best_loss, best_state, best_pass, bad = np.inf, None, -1, 0
    for ep in range(MAX_PASSES):
        t1 = time.time()
        net.train()
        seqs = make_sequences(train, rng)
        order = rng.permutation(len(seqs))
        tot = cnt = 0.0
        for b in range(0, len(order), BATCH_SEQ):
            bs = seqs[order[b:b + BATCH_SEQ]]
            xb = torch.from_numpy(np.stack([train[j]["X"][st:st + SEQ_LEN] for j, st in bs]))
            yb = torch.from_numpy(np.stack([train[j]["y"][st:st + SEQ_LEN] for j, st in bs]))
            opt.zero_grad()
            loss = lossf(net(xb).reshape(-1, 5), yb.reshape(-1))
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), CLIP)
            opt.step()
            tot += loss.item() * yb.numel(); cnt += yb.numel()
        msg = f"  fold {k} pass {ep} train loss {tot/cnt:.3f}"
        if EARLY_STOP:
            vl = val_loss(net, val, w)
            msg += f" | val loss {vl:.3f}"
            if vl < best_loss - 1e-4:
                best_loss, best_state, best_pass, bad = vl, copy.deepcopy(net.state_dict()), ep, 0
            else:
                bad += 1
        log(msg + f" | {time.time()-t1:.0f} s")
        if EARLY_STOP and bad >= PATIENCE:
            break
    if EARLY_STOP:
        net.load_state_dict(best_state)
    torch.save(net.state_dict(), f"cnn_lstm_models/{NAME}/fold{k}.pt")

    for n in test:
        P = predict_proba(net, n)
        s, e = n["win"]
        for key, sl in (("cut", slice(s, e)), ("whole", slice(None))):
            res[key]["y"].extend(n["y"][sl]); res[key]["pred"].extend(P[sl].argmax(1))
            res[key]["group"].extend([n["group"]] * len(n["y"][sl])); res[key]["proba"].append(P[sl])
    log(f"fold {k} done: {ep + 1} passes" + (f", best pass {best_pass}" if EARLY_STOP else "")
        + f" | {time.time()-t0:.0f} s")
    np.savez_compressed(f"{NAME}_predictions.npz",
                        **{f"{key}_{f}": (np.concatenate(v[f]) if f == "proba" else np.asarray(v[f]))
                           for key, v in res.items() for f in v})

# ---------- scores (same panel as run A) and paired comparisons ----------
def panel(yt, yp, g):
    yt, yp, g = np.array(STAGES)[yt], np.array(STAGES)[yp], np.asarray(g)
    subj = {s: cohen_kappa_score(yt[g == s], yp[g == s]) for s in sorted(set(g))}
    k = np.array(list(subj.values()))
    return dict(kappa_mean=k.mean(), kappa_sd=k.std(ddof=1) if len(k) > 1 else 0.0, kappa_min=k.min(),
                kappa_max=k.max(), kappa_pooled=cohen_kappa_score(yt, yp), acc=accuracy_score(yt, yp),
                macro_f1=f1_score(yt, yp, labels=STAGES, average="macro"),
                recall=dict(zip(STAGES, map(float, recall_score(yt, yp, labels=STAGES, average=None)))),
                per_subject=subj)

refs = {"cut": {}, "whole": {}}
if os.path.exists(RF_CSV):
    import pandas as pd
    rf = pd.read_csv(RF_CSV)
    refs["cut"]["RF (row 21)"] = dict(zip(rf["group"], rf["cohens_kappa"]))
if os.path.exists(A_JSON):
    a = json.load(open(A_JSON))
    for key in ("cut", "whole"):
        refs[key]["CNN (run A)"] = a[key]["per_subject"]

summary = {}
for key in ("cut", "whole"):
    p = panel(res[key]["y"], res[key]["pred"], res[key]["group"]); summary[key] = p
    log(f"\nCNN+BiLSTM, {key} test nights: kappa {p['kappa_mean']:.3f} (sd {p['kappa_sd']:.3f}, "
        f"{p['kappa_min']:.3f}-{p['kappa_max']:.3f}) | pooled {p['kappa_pooled']:.3f} | acc {p['acc']:.3f} | "
        f"macro-F1 {p['macro_f1']:.3f} | recall " + "  ".join(f"{s} {v:.2f}" for s, v in p["recall"].items()))
    for name, ref in refs[key].items():
        gs = sorted(p["per_subject"])
        d = np.array([p["per_subject"][s] - ref[s] for s in gs])
        yng = np.array([int(s[3:]) < 20 for s in gs])
        pv = wilcoxon(d).pvalue if len(gs) > 5 else float("nan")
        log(f"  vs {name}: {d.mean():+.3f}, {int((d > 0).sum())}/{len(gs)} subjects better, Wilcoxon p = {pv:.2g}"
            f" | young {d[yng].mean() if yng.any() else float('nan'):+.3f}, older {d[~yng].mean() if (~yng).any() else float('nan'):+.3f}")
json.dump(summary, open(f"{NAME}_results.json", "w"), indent=1, default=float)
log("ALL DONE " + time.strftime('%Y-%m-%d %H:%M'))
