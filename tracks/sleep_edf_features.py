"""
tracks.sleep_edf_features — kept so older notebooks and scripts still import.

The T7 feature switches (spindle, night_norm, context) now live in
`sleep_edf.SleepEDFTrack` itself, OFF by default:

    SleepEDFTrack(cfg={"spindle": True, "context": True})

`FeatureSleepTrack` is just another name for `SleepEDFTrack`.
"""
from sleep_edf import (SleepEDFTrack, SPINDLE_BAND, SPINDLE_MIN_S, SPINDLE_MAX_S,  # noqa: F401
                       SPINDLE_THR, SPINDLE_NAMES, sigma_envelope, count_bursts,
                       spindle_features, normalise_per_night, add_context)

FeatureSleepTrack = SleepEDFTrack
