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

---

# CM2013 — Signal Processing and Data Analytics in Biomedical Engineering

Course code repository for **CM2013** (KTH, HT26), the companion course to
*Biomedical Signal Processing & Data Analytics: From Physiology to Machine
Learning*. Contains the demo notebooks, the formative labs, and the capstone
project scaffold.

**→ [Notebook gallery](https://farhad-abtahi.github.io/CM2013/)** — every demo, lab, and
capstone-track notebook in one searchable, filterable page, each with its Colab/View/
JupyterLite/download links already wired up.

## Structure

```
notebooks/    Book demo notebooks — reproduce the book's figures & worked examples
              (ch01–ch16, one per chapter) plus one track_*.ipynb per capstone track
labs/         Type-2 lab notebooks — one per chapter (lab01–lab14), the design
              clinic (after Ch11), and the lab16 capstone-planning worksheet.
              Formative — nothing to submit; see the course's Lab_Instructions.
tracks/       Capstone project scaffold: adapter.py (the shared pipeline
              interface) + 6 track adapters, each with a dataset card, and the
              grading rubric / individual-assessment documents
src/bsp/      Shared Python library the notebooks import (loaders, metrics,
              plotting style, sanity checks)
src/figures/  Pre-rendered book figures used by the demo notebooks
tests/        Regression test suite for the track adapters and shared library
```

## Three ways to run every notebook

Every notebook (demo, track, and lab) carries three badges:

| Badge | What it gives you | Best for |
|---|---|---|
| **Open in Colab** | A real, runnable Jupyter environment in the cloud (free Google account) | Actually running/editing the code |
| **View** | A fast, self-hosted static rendered view with all outputs already shown | Reading without running anything |
| **JupyterLite** | An in-browser Jupyter environment — no install, no account, runs entirely client-side (Pyodide) | Quick interactive runs without leaving the browser |

You can also clone the repo and run notebooks locally — see **Local setup** below.

## Local setup

```bash
git clone https://github.com/farhad-abtahi/CM2013.git
cd CM2013
pip install -r requirements.txt
# Only needed for the capstone tracks' real-data loaders (mne, wfdb):
pip install -r requirements-real.txt
```

For an exact, reproducible environment matching what these notebooks were
validated against, use `requirements-lock.txt` instead of `requirements.txt`.

## Capstone datasets — you download them, not us

The capstone tracks (`tracks/`) never bundle real data in this repo — `git clone`
gets you code only. Each track's adapter downloads its dataset directly from the
original source **the first time you run it**, from the links below. You're
downloading directly from the source and are bound by its own license, not a
copy we redistribute.

| Track | Dataset | License | Source |
|---|---|---|---|
| `sleep_edf` | Sleep-EDF Database (PhysioNet) | ODC-BY (open, attribution) | https://physionet.org/content/sleep-edfx/1.0.0/ |
| `ecg_cinc2017` | PhysioNet/CinC Challenge 2017 (AF) | Open (PhysioNet Challenge) | https://physionet.org/content/challenge-2017/1.0.0/ |
| `ctg_ctu_uhb` | CTU-UHB Intrapartum Cardiotocography (PhysioNet) | ODC-BY (open, attribution) | https://physionet.org/content/ctu-uhb-ctgdb/1.0.0/ |
| `emg_ninapro` | Ninapro DB1 (surface EMG) | **CC BY-NC-ND** — non-commercial, no derivatives; cite Atzori et al. (2014) | https://ninapro.hevs.ch/instructions/DB1.html |
| `har` | UCI Human Activity Recognition | Open (UCI ML Repository) | https://archive.ics.uci.edu/dataset/341/ |
| `bci_eegmmidb` | EEG Motor Movement/Imagery DB (PhysioNet) | ODC-BY (open, attribution) | https://physionet.org/content/eegmmidb/1.0.0/ |

All six are **open-direct downloads — no signed data-use agreement required**.
Ninapro's CC BY-NC-ND terms are the one that actually restrict what you can do
with the *data* (non-commercial, no redistribution of modified data) — this
doesn't affect the adapter code, which is MIT-licensed.

## License

- **Code** (`tracks/*.py`, `src/bsp/*.py`, `tests/*.py`, CI scripts) — MIT, see `LICENSE`.
- **Notebooks and written content** (`notebooks/`, `labs/`, the Markdown docs
  under `tracks/`) — CC BY-NC-SA 4.0, see `LICENSE-CONTENT.md`.

## The book

This repo is the code companion to *Biomedical Signal Processing & Data
Analytics: From Physiology to Machine Learning*.
