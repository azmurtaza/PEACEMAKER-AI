<div align="center">

<img src="assets/peacemaker_helmet.png" width="120" alt="Peacemaker AI">

# Peacemaker AI

**A machine learning antivirus for Windows executables, with a desktop interface.**

*Keeping the peace is worth any price.*

</div>

![Dashboard](docs/screenshots/dashboard.png)

## What this is

Peacemaker AI is a desktop antivirus built in Python. Instead of matching files against a list of
known signatures, it reads the structure of a Windows executable and asks a trained model whether
that structure looks like malware. That means it can flag samples it has never seen before, which a
pure signature scanner cannot do.

The whole thing runs locally. Files never leave your machine. There is an optional cloud lookup for
files the model is unsure about, and even then only a SHA-256 hash is sent, never the file itself.

This started as an information security project and grew into something usable: a scanner engine, a
real time folder watcher, a quarantine vault with restore and delete, a cloud reputation fallback,
and a dark interface that shows you what the engine actually did rather than just a green tick.

## What it is based on

| Piece | What it is | Why it is here |
|---|---|---|
| [EMBER](https://github.com/elastic/ember) | Elastic's open dataset and feature extractor for Windows PE files | Turns any executable into a 2381 value feature vector |
| [LightGBM](https://lightgbm.readthedocs.io/) | Gradient boosting framework from Microsoft | Trains fast on a million rows, runs a prediction in milliseconds |
| [LIEF](https://lief-project.github.io/) and [pefile](https://github.com/erocarrera/pefile) | PE parsing libraries | Read headers, sections, imports and resources |
| [watchdog](https://pythonhosted.org/watchdog/) | Filesystem event library | Powers the live shield that watches a folder |
| [CustomTkinter](https://customtkinter.tomschimansky.com/) | Themed widget layer on top of Tkinter | The interface, with no web stack and no Electron |
| [VirusTotal](https://www.virustotal.com/) | Multi engine reputation service | Optional second opinion on uncertain verdicts |

The model shipped in `models/` was trained on close to a million EMBER records. EMBER labels files as
malicious, benign, or unlabelled, so the classifier has three classes and the unlabelled class is
treated as uncertain rather than being thrown away.

Reported on a held out set of 199,956 samples:

| Metric | Score |
|---|---|
| Accuracy | 97.05% |
| Precision | 97.01% |
| Recall | 97.09% |
| F1 score | 97.05% |

## What it can do

### Scan a single file

Point it at an `.exe`, `.dll`, `.sys`, `.scr` or `.com` file. You get a verdict, a confidence score,
the kind of threat the heuristics think it is, the recommended action, and a breakdown of which
stages of the engine ran on that specific file.

![File scan showing a detected threat](docs/screenshots/file-scan-threat.png)

Clean files get the same treatment, so you can see the engine actually looked rather than skipped.

![File scan showing a clean file](docs/screenshots/file-scan-clean.png)

When the model lands between the bands it says so instead of guessing. A file in the review band is
yours to judge, and the quarantine button is still one click away.

![File scan showing a file that needs review](docs/screenshots/file-scan-review.png)

### Scan a whole folder

Walk a directory tree and check every executable in it. The counter updates as it goes, and anything
flagged can be quarantined from the results list without leaving the page.

![Folder scan results](docs/screenshots/folder-scan.png)

### Watch a folder in the background

The live shield watches a folder and all of its subfolders. Any executable that gets created or
modified is scanned about a second after the write settles. Non executable files are skipped so the
watcher stays cheap. Every event lands in a log you can read.

![Live shield](docs/screenshots/live-shield.png)

### Quarantine, restore, delete

Quarantining copies the file into `quarantine_vault/`, appends `.LOCKED` to the name so it cannot be
launched by a double click, deletes the original, and writes an entry to `logs/quarantine.json`.

Nothing is destroyed until you say so. Restore puts the file back where it came from, recreating the
folder if it has since been deleted. Delete removes it from the vault permanently. The vault also
resyncs itself on load, so files added or removed by hand still show the right status.

![Quarantine vault](docs/screenshots/quarantine.png)

### Ask the cloud, but only when it matters

If the local model is confident, nothing is sent anywhere. If it is not, and you have turned the
feature on and added a VirusTotal key, the file hash gets looked up and the answer can move the
verdict. It can never override a signature match, and results are cached for 24 hours so the free
tier limit of four lookups a minute goes further.

![Cloud reputation](docs/screenshots/cloud-reputation.png)

### See the whole picture

The overview page carries the current system state, session counters, the last few vault actions,
and the model's own scores, so you can tell at a glance whether anything needs your attention.

![Overview with nothing to report](docs/screenshots/dashboard-idle.png)

### Settings and engine detail

Notifications, auto quarantine for high confidence detections, the paths the app writes to, and a
plain explanation of the detection path.

![Settings](docs/screenshots/settings.png)

## How detection works

Every scan runs through the same four stages, and the result card tells you which ones fired.

1. **Signature check.** SHA-256 of the file against a small blacklist, plus a raw byte search for the
   EICAR test string. A match here is an instant verdict at 100% and the model is never loaded.
2. **Feature extraction.** EMBER turns the raw bytes into 2381 features: byte histograms, byte entropy
   histograms, string statistics, section names and sizes, imports, exports, and header fields. A
   second lightweight extractor pulls a handful of heuristic features used to name the threat.
3. **Ensemble prediction.** Three LightGBM models each produce class probabilities, the probabilities
   are averaged, and the average is calibrated into a confidence band.
4. **Cloud reputation.** Only reached when the verdict is uncertain and the feature is switched on.

If a file has an executable extension but cannot be parsed, that is treated as suspicious in itself,
since packers and corrupted headers are a common evasion trick. The exception is a file carrying a
valid signature, which is trusted instead.

### Confidence bands

| Band | Range | What it means |
|---|---|---|
| Clean | 90% to 99% | The model is confident the file is fine |
| Needs review | 70% to 94% | Not confident either way, decide for yourself |
| Malicious | 95% to 100% | Confident enough to recommend immediate quarantine |

The engine deliberately leans towards the middle band rather than forcing a call. A file it is not
sure about is more useful to you as a question than as a wrong answer.

### Threat naming

When something is flagged, a set of heuristics on the PE metadata picks a label:

| Signal | Label |
|---|---|
| Section or resource entropy above 7.2 | Ransomware or encrypted payload |
| Several suspicious strings, for example `powershell`, `socket`, `urlmon` | Trojan or botnet |
| Few sections but a large file | Worm or dropper |
| Almost no imports on a large binary | Packed malware |
| Sections with unusual flags | Trojan or packer |

These names are a hint about what you are looking at, not a formal family classification.

## Testing

The interface and the scanner logic were tested against real malware, not just the EICAR test file.

Samples came from [VirusShare](https://virusshare.com/), which is the largest public repository of
live malware samples. Access to VirusShare is not open to everyone: you have to request an account
and explain what you intend to do with it, and the operators decide whether to grant it. Permission
was requested and granted for this project before any samples were downloaded.

All testing with live samples was done inside an isolated virtual machine:

- The VM had no shared folders, no shared clipboard, and no network bridge to the host.
- Snapshots were taken before each batch and the machine was rolled back afterwards.
- Samples stayed inside the VM at all times and were never copied to the host.
- Detection was checked in both directions: known bad samples had to be flagged, and known good
  Windows binaries such as `calc.exe` and installed application executables had to come back clean,
  so that false positives were measured and not assumed away.

Alongside that, the repository contains unit and integration tests for the pieces that do not need
live samples:

```bash
python src/test_ui_logic.py            # blacklist and threshold behaviour
python src/test_quarantine_backend.py  # quarantine, restore, delete
python src/test_cloud_integration.py   # cloud lookup and caching
python src/test_realtime.py            # folder watcher
python src/test_comprehensive.py       # end to end pass
```

> If you want to repeat the live sample testing, do it in a disposable virtual machine with
> networking disabled. Do not run unknown executables on a machine you care about.

## Getting it running

You need Python 3.9 or newer on Windows. The scanner core works on Linux and macOS as well, but the
targets are Windows PE files and desktop notifications are Windows only.

```bash
git clone https://github.com/azmurtaza/PEACEMAKER-AI.git
cd PEACEMAKER-AI
pip install -r requirements.txt
python src/gui.py
```

The trained models are already in `models/`, so the app is usable straight after install.

If LIEF or EMBER give you trouble on install, they are the two fussiest dependencies. EMBER is
usually installed straight from source:

```bash
pip install git+https://github.com/elastic/ember.git
```

### Turning on cloud lookups

1. Make a free account at virustotal.com and copy your API key.
2. Open **Cloud Reputation** in the app, paste the key, press **Save Key**.
3. Flip the switch.

The key is written to `config/cloud_config.json` on your machine. If you fork this repository, add
that file to `.gitignore` before you commit, since an API key is a credential.

## Training your own model

You need the EMBER dataset converted to `data/train.parquet` and `data/test.parquet` first.

```bash
python src/model_training.py                  # 400k sample default
python src/model_training.py --full-dataset   # everything
python src/train_ensemble.py                  # the three model ensemble
```

Both scripts are set up for GPU training through LightGBM. On a laptop RTX 3050 the full dataset
takes about half an hour, against several hours on CPU. If you do not have a supported GPU, change
`device='gpu'` to `device='cpu'` in the classifier setup. See `TRAINING_GUIDE.md` and `GPU_SETUP.md`
for the details.

`src/data_pipeline.py` builds a small CSV dataset from loose files in `data/raw_files/` if you want
to experiment with your own features instead of EMBER's.

## Project layout

```
assets/            Helmet artwork used for the logo and window icon
config/            Cloud scanning configuration
data/              Datasets and raw sample folder
logs/              Quarantine log and cloud response cache
models/            Trained classifiers and metadata
quarantine_vault/  Isolated files, created on first quarantine
src/
  gui.py                  Application window, pages, all interface behaviour
  scanner_engine.py       Signature check, prediction, calibration, verdicts
  feature_extraction.py   PE and raw byte feature extraction
  ember_adapter.py        Wrapper around EMBER's extractor
  model_training.py       Single model training
  train_ensemble.py       Three model ensemble training
  realtime_protection.py  Folder watcher
  quarantine.py           Vault, log, restore, delete, resync
  cloud_reputation.py     VirusTotal lookups and caching
  notifications.py        Windows toast notifications
  ui/
    theme.py              Colours, spacing, type scale
    icons.py              Icon set drawn with Pillow
    graphics.py           Status dial, gauges, dashed panels
    widgets.py            Cards, tiles, chips, nav, pipeline view
```

## About the interface

Tkinter draws circles and arcs without anti aliasing, which looks rough next to text. Every curved
element in this app, the status dial, the confidence gauge and the dashed drop zone, is painted with
Pillow at two or three times the final size and scaled down, then handed to Tk as an image. The
icons are drawn the same way on a 24 unit grid rather than using emoji, so they look identical on
every machine and can be tinted to any colour.

Colours, spacing and font sizes all live in `src/ui/theme.py`. Status colours are reserved for
verdicts, so red on screen always means the same thing wherever you see it.

## Known limits

- Windows PE files only. It will not detect malicious scripts, documents, or Linux binaries.
- The blacklist is tiny by design. Detection is the model's job, not a signature list's.
- Confidence values are calibrated to be readable, not to be true probabilities. A 98% verdict means
  the model is very sure, not that there is a 98% chance the file is malware.
- Nothing here hooks the kernel or intercepts execution. The live shield reacts to a file appearing
  on disk, it does not stop that file from running.
- This is a project built to learn how machine learning detection works. It is not a replacement for
  a maintained commercial antivirus on a machine that matters.

## Credits

EMBER dataset and feature extractor by Elastic. LightGBM by Microsoft. Malware samples for testing
from VirusShare, used with permission inside an isolated virtual machine. Reputation data from
VirusTotal.
