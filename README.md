# Peacemaker AI

Peacemaker AI is a Windows desktop prototype for malware detection. It classifies Portable Executable (PE) files from features extracted directly from the file, without running the executable. Its main classifier combines three LightGBM models trained on the [EMBER dataset](https://github.com/elastic/ember).

## What you can explore

- Scan individual PE files or folders from the Python desktop interface.
- Review the classifier's verdict and confidence.
- Inspect the quarantine interface and the optional cloud reputation integration.

This is an experimental classifier. Its scores are model predictions, and the project is intended for research and learning.

## Open the desktop prototype on Windows

From the repository root, create a Python environment and install the EMBER feature extractor from its upstream repository alongside [the project's dependencies](requirements.txt). The desktop interface also imports Pillow, and EMBER imports tqdm.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install "ember @ git+https://github.com/elastic/ember.git" Pillow tqdm -r requirements.txt
.\.venv\Scripts\python src/gui.py
```

The app loads the bundled estimators from [models/](models/). A fresh Python 3.12 setup opened the interface and loaded all three models, but scikit-learn 1.10.0 rejected EMBER's feature input on a benign executable. A scan that falls back after this error has bypassed the model, so its verdict cannot be used to evaluate the ensemble.

## Read the code

| Area | Start here |
| --- | --- |
| Desktop interface | [src/gui.py](src/gui.py) |
| Feature extraction | [src/ember_adapter.py](src/ember_adapter.py) and [src/feature_extraction.py](src/feature_extraction.py) |
| Classification and verdicts | [src/scanner_engine.py](src/scanner_engine.py) |
| Model training | [src/train_ensemble.py](src/train_ensemble.py) and the [training guide](TRAINING_GUIDE.md) |
| Interpreting results | [Confidence system](CONFIDENCE_SYSTEM.md) |
| Optional cloud reputation | [Cloud scanning guide](CLOUD_SCANNING.md) |
