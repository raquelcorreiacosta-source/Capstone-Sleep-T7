# Team T7 — Sleep staging on Sleep-EDF (CM2013 capstone)

Raquel Costa · Diana Rafaela Stanciu · Francesca Colonna

Five-stage sleep staging (W, N1, N2, N3, REM) from one EEG channel (Fpz-Cz), the horizontal EOG and the
chin EMG of the Sleep-EDF Sleep-Cassette recordings, 30-s epochs, split by subject.

**Final model:** the average of the probabilities of a random forest on 42 hand-made features and a
CNN + BiLSTM on the raw signals (`tracks/RESULTS.md`, row 28).

| | Cohen's κ, whole nights |
|---|---|
| Expected (10-fold cross-validation by subject, 68 subjects, `EXPECTED_SCORE.md`) | 0.832 ± 0.027 across folds |
| Hold-out (10 subjects, predicted once, `predictions.csv`) | 0.825 pooled · 0.828 mean per subject |

### How to run it

**Entry point: [`notebooks/track_sleep_edf_cnn.ipynb`](notebooks/track_sleep_edf_cnn.ipynb).** It runs the
whole pipeline (load → integrity check → preprocessing → CNN + BiLSTM → RF + CNN average → hold-out) and
reproduces every number above.

```bash
# Python 3.11. On a machine without a GPU, install the (smaller) CPU build of PyTorch first:
python -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-lock.txt -r requirements-real.txt
```

Then open the notebook and run all cells top to bottom (Jupyter or VS Code, kernel started in `notebooks/`).

| Setting | What it does | Time (8-core laptop, CPU) |
|---|---|---|
| default (`USE_REAL = True`, `RUN_FULL = False`) | downloads the 68 training subjects once (cached in `notebooks/data_cache/`, ~12 GB more for the network input, both ignored by git), loads the 10 saved fold networks (`notebooks/cnn_lstm_models/notebook/`) and the saved RF probabilities, and only predicts | about 20 min after the download |
| `RUN_FULL = True` | retrains the 10 fold networks | about 3.5 h |
| `USE_REAL = False` (first code cell) | runs every cell on 5 synthetic nights (`track.smoke()`), no download, numbers are not results | about 1 min |

The hold-out is never predicted twice: `predictions.csv` (repository root) already exists, so section 12
only scores it. Don't move or delete that file.

The second notebook, [`notebooks/track_sleep_edf.ipynb`](notebooks/track_sleep_edf.ipynb), is the
random-forest pipeline on its own, with the signal-processing, feature and error-analysis figures (about
1.5–2 h). It is not needed to reproduce the final numbers.

### Where things are

| File | What it is |
|---|---|
| `tracks/RESULTS.md` | iteration log: every experiment, its spread, kept or not, and its commit |
| `EXPECTED_SCORE.md` | the hold-out estimate, committed before the hold-out was downloaded |
| `predictions.csv` | hold-out predictions, `record,epoch,label` |
| `tracks/integrity.py` | data integrity check (broken nights, flat or clipped epochs) |
| `notebooks/run_*.py` | the scripts of the earlier experiments logged in `RESULTS.md` |
| `course_material/` | course files the project does not use (book demos, labs, other tracks' notebooks) |

Built on the CM2013 course repository (https://github.com/farhad-abtahi/CM2013). Licenses: code MIT
(`LICENSE`), notebooks and written content CC BY-NC-SA 4.0 (`LICENSE-CONTENT.md`). Sleep-EDF data:
PhysioNet, ODC-BY, downloaded by the notebook, never committed.
