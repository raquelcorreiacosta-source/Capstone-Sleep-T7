"""
tracks.sleep_edf_features — team T7's feature-extraction experiments (module 3).

`FeatureSleepTrack` is the supplied `SleepEDFTrack` plus two opt-in ideas. Both
are OFF by default, so `FeatureSleepTrack()` reproduces the supplied baseline
exactly; switch ONE idea on at a time to compare it against that baseline:

    FeatureSleepTrack(cfg={"spindle": True})       # idea 1: spindle features
    FeatureSleepTrack(cfg={"night_norm": True})    # idea 2: per-night normalisation
    FeatureSleepTrack(cfg={"context": True})       # idea 3: neighbouring-epoch context

The spectral switches need no new code; they already live on the parent class:

    FeatureSleepTrack(cfg={"spectral_method": "multitaper"})   # or "periodogram", "ar"
"""
from __future__ import annotations
import numpy as np
from scipy.signal import butter, filtfilt, hilbert

from sleep_edf import SleepEDFTrack

#: Sleep-spindle band (AASM: 11-16 Hz) and duration limits (0.5-2 s).
SPINDLE_BAND = (11.0, 16.0)
SPINDLE_MIN_S, SPINDLE_MAX_S = 0.5, 2.0
#: A burst counts as a spindle when the sigma envelope exceeds this many times
#: the NIGHT's median envelope. Fixed in advance, not tuned on results.
SPINDLE_THR = 2.5

SPINDLE_NAMES = ["spindle_env_max", "spindle_env_ratio", "spindle_count"]


def sigma_envelope(eeg_epochs, fs, band=SPINDLE_BAND, order=4):
    """Band-pass every epoch to the spindle band, then take the Hilbert envelope
    (the instantaneous amplitude of the 11-16 Hz rhythm). Shape: (n_epochs, n_samples)."""
    nyq = fs / 2.0
    b, a = butter(order, [band[0] / nyq, band[1] / nyq], "band")
    sigma = filtfilt(b, a, np.asarray(eeg_epochs, float), axis=-1)
    return np.abs(hilbert(sigma, axis=-1))


def count_bursts(env, thr, fs, min_s=SPINDLE_MIN_S, max_s=SPINDLE_MAX_S):
    """Number of runs where `env` stays above `thr` for min_s..max_s seconds."""
    above = np.concatenate([[False], env > thr, [False]])
    edges = np.flatnonzero(np.diff(above.astype(int)))
    durations = (edges[1::2] - edges[::2]) / fs
    return int(np.sum((durations >= min_s) & (durations <= max_s)))


def spindle_features(eeg_epochs, fs):
    """Three spindle features per epoch, from the sigma-band Hilbert envelope:

    * `spindle_env_max`   — the strongest 11-16 Hz burst in the epoch;
    * `spindle_env_ratio` — that peak relative to the epoch's own median envelope
      (a short burst stands out; steady sigma activity does not);
    * `spindle_count`     — bursts of 0.5-2 s above SPINDLE_THR x the night's median.

    The threshold uses only this one night's own signal (no labels, no other
    subject), so it is stateless with respect to the CV folds."""
    env = sigma_envelope(eeg_epochs, fs)
    env_max = env.max(axis=1)
    env_ratio = env_max / (np.median(env, axis=1) + 1e-12)
    thr = SPINDLE_THR * np.median(env)
    counts = np.array([count_bursts(e, thr, fs) for e in env], float)
    return np.column_stack([env_max, env_ratio, counts])


def normalise_per_night(X):
    """Robust z-score of every feature column WITHIN one night: (x - median) / IQR.

    Uses only that night's own epochs and no labels, so it does not leak across
    subjects (a z-score fitted on ALL recordings pooled would). Median/IQR instead
    of mean/SD because band powers are heavily skewed."""
    X = np.asarray(X, float)
    med = np.median(X, axis=0)
    q75, q25 = np.percentile(X, [75, 25], axis=0)
    iqr = q75 - q25
    iqr[iqr < 1e-12] = 1.0           # a constant column stays 0 instead of dividing by 0
    return (X - med) / iqr


def add_context(X):
    """Append the previous and the next epoch's features to every epoch.

    Scorers never stage an epoch alone: AASM transition rules look at the epochs
    around it (e.g. N1 sits between W and N2). Works within ONE night only, uses
    no labels, so nothing crosses a subject. The first/last epoch reuse their own
    values as the missing neighbour. Shape: (n, d) -> (n, 3d)."""
    X = np.asarray(X, float)
    prev = np.vstack([X[:1], X[:-1]])
    nxt = np.vstack([X[1:], X[-1:]])
    return np.hstack([X, prev, nxt])


class FeatureSleepTrack(SleepEDFTrack):
    #: the two new knobs are first-class cfg keys (see TrackAdapter.SUPPORTED_CFG_KEYS)
    SUPPORTED_CFG_KEYS = SleepEDFTrack.SUPPORTED_CFG_KEYS | {"spindle", "night_norm", "context"}

    def extract_features(self, rec, cfg=None):
        cfg = self._cfg(cfg)
        X, y, group = super().extract_features(rec, cfg)
        if cfg.get("spindle"):
            X = np.hstack([X, spindle_features(rec.epochs["eeg"], rec.fs)])
        if cfg.get("night_norm"):
            X = normalise_per_night(X)
        if cfg.get("context"):
            X = add_context(X)
        return X, y, group

    def feature_names(self, cfg=None):
        cfg = self._cfg(cfg)
        names = super().feature_names(cfg)
        if cfg.get("spindle"):
            names = names + SPINDLE_NAMES
        if cfg.get("context"):
            names = names + [n + "_prev" for n in names] + [n + "_next" for n in names]
        return names
