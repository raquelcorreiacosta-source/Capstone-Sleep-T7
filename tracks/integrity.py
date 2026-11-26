"""Data integrity check for Sleep-EDF (T7) — one copy, imported by the notebook and the scripts.

Run it on the raw, unfiltered recordings, BEFORE the night cut and the band-pass: a filter
moves samples off the sensor rail and smooths flatlines, so the checks would miss them.

    from integrity import attach_rails, screen, train_mask_for
    attach_rails(recs, "data_cache/sleep_edf")       # sensor limits from the EDF headers
    recs_ok, bad_nights, flagged = screen(recs)      # flags every epoch, drops broken nights
    ...  night cut, features (build_dataset) ...
    track.evaluate(X, y, groups, cfg=..., train_mask=train_mask_for(recs_cut))

Two levels:

* **Recording level** — a night that fails is unusable as a whole and is removed from the
  dataset (training AND testing), before cross-validation: wrong sampling rate, a channel
  missing or of the wrong shape, unknown labels, no sleep epoch. Report the exclusions.
* **Epoch level** — flags only. Each night gets `meta["broken"]` (bool per epoch) and
  `meta["broken_checks"]` (e.g. "EEG:rail >50%"); `night_cut()` crops them with the signal.

| Check          | Rule per 30-s epoch                                   | Channels      |
|----------------|-------------------------------------------------------|---------------|
| non-finite     | any NaN / ±Inf sample                                 | EEG, EOG, EMG |
| flatline       | identical consecutive samples for more than 1 s       | EEG, EOG, EMG |
| amp <5 µV      | peak-to-peak below 5 µV                               | EEG, EOG      |
| rail >50%      | more than half the samples at the sensor's limit      | EEG, EOG      |

The sensor limit (rail) is the physical min/max in the EDF header, set per night and per
channel (EEG Fpz-Cz is 12-bit, about ±165 to ±250 µV; EOG about ±850 to ±1180 µV). A sample
is at the rail when it is within half a quantisation step of it. A few rail samples are a
movement burst — a feature of Wake, so it is kept; more than half the epoch at the rail is
a saturated amplifier, i.e. no signal. The rail is also the upper amplitude limit: the old
fixed "amplitude > 1000 µV" rule was removed because the EEG rail is at most 248 µV (it could
never fire) and the EOG rail is 852-1176 µV (it never fired, and the rail check covers it).

**What the flags are used for** (`train_mask`): an epoch whose check is in `DROP_CHECKS` is
left out of the TRAINING folds only — it carries no signal, so it would teach the model
nothing true. Every epoch stays in the test folds and in the submission: the model meets
such epochs in practice, and dropping them from the test would flatter the score. A row is
dropped only AFTER feature extraction, so the context features (t-1, t+1) of the epochs around
it still see their true neighbours.

After flagging, `screen` sets non-finite samples to 0 so that no NaN reaches the features or
the classifiers (a NaN epoch is out of training anyway, and still gets a prediction at test).
"""
from __future__ import annotations

import glob
import os

import numpy as np
import pandas as pd

FS_EXPECTED = 100.0
EPOCH_S = 30
CHANNELS = ("eeg", "eog", "emg")
STAGES = {"W", "N1", "N2", "N3", "REM"}
EDF_LABELS = {"eeg": "EEG Fpz-Cz", "eog": "EOG horizontal", "emg": "EMG submental"}

FLAT_S = 1.0         # flatline: identical samples for more than 1 s
AMP_LOW = 5.0        # µV: peak-to-peak below this over the whole epoch = no signal
RAIL_FRAC = 0.5      # rail: more than half the epoch at the sensor's limit

# the EMG in Sleep-EDF is a 1 Hz envelope with its own scale: amplitude and rail rules do not apply
CHECKS = {"eeg": ["non-finite", "flatline", "amp <5 µV", "rail >50%"],
          "eog": ["non-finite", "flatline", "amp <5 µV", "rail >50%"],
          "emg": ["non-finite", "flatline"]}

# every check left means missing data, so a flagged epoch is left out of training
DROP_CHECKS = {"non-finite", "flatline", "amp <5 µV", "rail >50%"}


# ---------------------------------------------------------------- sensor limits
def edf_rails(psg_path):
    """{channel label: (physical min, physical max, quantisation step)} in µV, from the EDF
    header alone (no signal is read)."""
    with open(psg_path, "rb") as f:
        head = f.read(256)
        ns = int(head[252:256])
        sig = f.read(ns * 256)

    def field(offset, width):          # offset = total width of the fields before, per signal
        return [sig[offset * ns + i * width: offset * ns + (i + 1) * width].decode("ascii").strip()
                for i in range(ns)]

    labels, units = field(0, 16), field(96, 8)
    pmin, pmax, dmin, dmax = field(104, 8), field(112, 8), field(120, 8), field(128, 8)
    scale = {"uv": 1.0, "mv": 1e3, "v": 1e6}
    out = {}
    for lab, u, a, b, c, d in zip(labels, units, pmin, pmax, dmin, dmax):
        k = scale.get(u.lower().replace("µ", "u"), 1.0)
        lo, hi = float(a) * k, float(b) * k
        out[lab] = (lo, hi, (hi - lo) / (float(d) - float(c)))
    return out


def attach_rails(recs, edf_dir):
    """Store each night's sensor limits in `rec.meta["rails"]` = {"eeg": (lo, hi, step), ...}.
    Looks for `<meta["record"]>-PSG.edf` anywhere under `edf_dir`. Returns the records whose
    EDF was not found (the rail check is then skipped for them, and `screen` says so)."""
    files = {os.path.basename(p).split("-")[0]: p
             for p in glob.glob(os.path.join(edf_dir, "**", "*PSG.edf"), recursive=True)}
    missing = []
    for rec in recs:
        path = files.get(rec.meta.get("record"))
        if path is None:
            missing.append(rec.meta.get("record"))
            continue
        r = edf_rails(path)
        rec.meta["rails"] = {ch: r[lab] for ch, lab in EDF_LABELS.items() if lab in r}
    return missing


# ---------------------------------------------------------------- recording level
def recording_problems(rec):
    """Night-level integrity: a list of problems (empty = OK)."""
    probs, n, n_samp = [], len(rec.labels), int(EPOCH_S * FS_EXPECTED)
    if rec.fs != FS_EXPECTED:
        probs.append(f"fs = {rec.fs} Hz")
    for ch in CHANNELS:
        if ch not in rec.epochs:
            probs.append(f"{ch} missing")
        elif rec.epochs[ch].shape != (n, n_samp):
            probs.append(f"{ch} shape {rec.epochs[ch].shape}, expected ({n}, {n_samp})")
    unknown = set(np.unique(rec.labels)) - STAGES
    if unknown:
        probs.append(f"unknown labels {sorted(unknown)}")
    if not (np.asarray(rec.labels) != "W").any():
        probs.append("no sleep epoch")
    return probs


# ---------------------------------------------------------------- epoch level
def longest_flat(X):
    """Longest run of identical consecutive samples in each epoch (in samples)."""
    same = np.diff(X, axis=-1) == 0
    out = np.zeros(len(X), int)
    for i in np.flatnonzero(same.any(axis=1)):
        edges = np.diff(np.concatenate([[0], same[i].astype(int), [0]]))
        out[i] = (np.flatnonzero(edges == -1) - np.flatnonzero(edges == 1)).max() + 1
    return out


def rail_fraction(X, rail):
    """Share of each epoch's samples at the sensor limit; `rail` = (lo, hi, step) in µV."""
    lo, hi, step = rail
    return ((X >= hi - step / 2) | (X <= lo + step / 2)).mean(axis=1)


def epoch_flags(X, fs, checks, rail=None):
    """The checks on one channel's epochs X (n_epochs x samples, µV) -> {check: bool array}.
    Without `rail` the rail check cannot run and returns all False."""
    finite = np.isfinite(X)
    Xc = np.where(finite, X, 0.0)          # so a NaN does not hide the other checks
    rules = {"non-finite":   lambda: ~finite.all(axis=1),
             "flatline":     lambda: longest_flat(Xc) > FLAT_S * fs,
             "amp <5 µV":    lambda: np.ptp(Xc, axis=1) < AMP_LOW,
             "rail >50%":    lambda: (rail_fraction(Xc, rail) > RAIL_FRAC if rail is not None
                                      else np.zeros(len(X), bool))}
    return {c: rules[c]() for c in checks}


def flag_epochs(rec):
    """Set `meta["broken"]` and `meta["broken_checks"]` on one (recording-level OK) night.
    Returns one row per (epoch, channel, check) that fired."""
    reasons = np.full(len(rec.labels), "", dtype=object)
    rails = rec.meta.get("rails", {})
    rows = []
    for ch in CHANNELS:
        hits = epoch_flags(rec.epochs[ch] * 1e6, rec.fs, CHECKS[ch], rails.get(ch))
        for check, hit in hits.items():
            for i in np.flatnonzero(hit):
                reasons[i] = f"{reasons[i]};{ch.upper()}:{check}".lstrip(";")
                rows.append({"night": rec.meta.get("record"), "subject": rec.group, "epoch": int(i),
                             "stage": rec.labels[i], "channel": ch.upper(), "check": check})
    rec.meta["broken"] = reasons != ""
    rec.meta["broken_checks"] = reasons.astype(str)
    return rows


def screen(recs, verbose=True):
    """Both levels on a list of raw recordings.

    Returns (recs_ok, bad_nights, flagged):
      recs_ok    — the nights that passed the recording level, with the epoch flags set;
      bad_nights — {record: [problems]} for the nights removed from the dataset;
      flagged    — DataFrame, one row per (night, epoch, channel, check) that fired.
    Non-finite samples of recs_ok are set to 0 in place, after they have been flagged.
    """
    bad = {r.meta.get("record"): p for r in recs if (p := recording_problems(r))}
    recs_ok = [r for r in recs if r.meta.get("record") not in bad]
    rows = [row for r in recs_ok for row in flag_epochs(r)]
    for r in recs_ok:
        for x in r.epochs.values():
            if not np.isfinite(x).all():
                x[~np.isfinite(x)] = 0.0
    flagged = pd.DataFrame(rows, columns=["night", "subject", "epoch", "stage", "channel", "check"])
    if verbose:
        _summary(recs, recs_ok, bad, flagged)
    return recs_ok, bad, flagged


def _summary(recs, recs_ok, bad, flagged):
    records = pd.Series([r.meta.get("record") for r in recs])
    nights = pd.Series([r.group for r in recs]).value_counts()
    no_rails = [r.meta.get("record") for r in recs_ok if "rails" not in r.meta]
    print(f"Recording level: {len(recs)} nights, {nights.size} subjects")
    print("  broken nights (removed):", bad or "none")
    print("  duplicate nights       :", sorted(records[records.duplicated()]) or "none")
    print("  subjects with < 2 nights:", sorted(nights[nights < 2].index) or "none")
    if no_rails:
        print(f"  rail check skipped (EDF header not found; call attach_rails): {no_rails}")
    n_ep = sum(len(r.labels) for r in recs_ok)
    n_bad = sum(int(r.meta["broken"].sum()) for r in recs_ok)
    n_drop = sum(int((~train_mask(r)).sum()) for r in recs_ok)
    print(f"\nEpoch level: {n_bad} of {n_ep} epochs flagged ({100 * n_bad / max(n_ep, 1):.2f} %), "
          f"in {flagged.night.nunique()} of {len(recs_ok)} nights; "
          f"{n_drop} would be left out of training")
    if len(flagged):
        print("\nFlags per channel and check:")
        print(flagged.groupby(["channel", "check"]).size().to_string())
        print("\nStage of the flagged epochs:")
        print(flagged.drop_duplicates(["night", "epoch"]).stage.value_counts().to_string())
        print("\nNights with the most flagged epochs:")
        per_night = flagged.drop_duplicates(["night", "epoch"]).groupby("night").size()
        n_night = pd.Series({r.meta.get("record"): len(r.labels) for r in recs_ok})[per_night.index]
        print(pd.DataFrame({"epochs": per_night, "% of night": (100 * per_night / n_night).round(2)})
              .sort_values("epochs", ascending=False).head(10).to_string())


def summary_line(recs_ok, bad):
    """One line for a results log: what the integrity check removed."""
    n_ep = sum(len(r.labels) for r in recs_ok)
    n_bad = sum(int(r.meta["broken"].sum()) for r in recs_ok)
    n_drop = sum(int((~train_mask(r)).sum()) for r in recs_ok)
    removed = f" {sorted(bad)}" if bad else ""
    return (f"integrity: {len(bad)} nights removed{removed} | "
            f"{n_bad} of {n_ep} epochs flagged, {n_drop} left out of training (kept in testing)")


# ---------------------------------------------------------------- how the flags are used
def train_mask(rec, drop=DROP_CHECKS):
    """True = the epoch may be used for TRAINING. Apply it to the training folds only."""
    return np.array([not ({c.split(":", 1)[1] for c in s.split(";")} & drop) if s else True
                     for s in rec.meta["broken_checks"]], dtype=bool)


def train_mask_for(recs, drop=DROP_CHECKS):
    """`train_mask` of each night, concatenated in the order `build_dataset(recs)` stacks the
    rows, so it lines up with X / y. Pass it to `evaluate(..., train_mask=...)`."""
    return np.concatenate([train_mask(r, drop) for r in recs])
