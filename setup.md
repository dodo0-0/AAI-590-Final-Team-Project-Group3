# Team project setup and execution

Run commands from the project root. These instructions cover the shared
Gaurav/Nitendra/Marco codebase: data audits, model training/calibration,
observable-quality masks and evaluation. They support development and
reproduction without declaring the integrated capstone complete.

## 1. Use the team repository

```powershell
git clone https://github.com/dodo0-0/AAI-590-Final-Team-Project-Group3.git
cd AAI-590-Final-Team-Project-Group3
git rev-parse HEAD
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

For an existing checkout, inspect `git status` and preserve local edits before
synchronizing. Work from the current team checkout rather than copying an
older individual workspace over merged code. Record the actual Git revision
used for each execution. See [team handoff](docs/team_handoff.md) for the
shared component and artifact inventory.

## 2. Choose dependencies

Core audit CLIs use the standard library. Tests require pytest. For notebooks:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-notebooks.txt
.\.venv\Scripts\python.exe -m ipykernel install --user --name aai590 --display-name "AAI590 Python"
```

Open notebooks in VS Code or an existing Jupyter installation; select
**AAI590 Python**. The requirements do not install a browser notebook server.
Install missing dependencies into the selected kernel's interpreter.

For models and Torch-dependent tests:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-training.txt
```

CPU is sufficient for development. Assignment 5.1 used Python 3.11.14 and
Torch 2.9.1+cpu. Obtain Nitendra's environment record for his exact run;
these direct pins are not a complete environment lock.

The original EDA notebook additionally imports pandas, NumPy, Matplotlib and
seaborn. To run it in a new environment:

```powershell
.\.venv\Scripts\python.exe -m pip install pandas numpy matplotlib seaborn
```

These visualization packages are not locked here; record resolved versions.
Reading saved outputs does not require rerunning the analysis.

## 3. Restore data and evidence

Obtain the team bundle and supplements using [the handoff guide](docs/handoff.md).
Preserve paths when extracting into a checkout:

```text
data/radio/Lower_Layer_Data.db
data/radio/extraction_manifest.json
data/radio/<original category/source directories>
results/radio_reconciliation_2026-11-13.json
results/cohort_group_manifest_ep1_ep2_2026-11-15.json
results/window_manifest_ep1_ep4_2026-11-15.json
results/split_manifest_ep1_ep5_2026-11-15.json
results/timing_audit_2026-11-15.json
results/eda_summary_2026-11-24.json
```

The selected subset contains the database and 49 source files. Verify supplied
checksums and retain extraction-manifest paths. The full archive and network
captures are unnecessary for this radio audit. No public Drive URL has been
provided here; request access from the team. Do not substitute another version
silently or commit data, environments or result bundles.

Nitendra's logs/predictions/checkpoints and Marco's mask export are separate
artifacts. Their presence on Drive and hashes were not independently verified
by this README update. Obtain them before reproducing documented results.

## 4. Run tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Run from the root so `pyproject.toml` adds `src/` to the import path. The
historical Assignment 5.1 tests under `initial-smoke-5-1/` are outside GitHub's
default `tests/` directory; run explicitly when reviewing that demo. Inspect
skips when Torch or scikit-learn is absent. Synthetic tests do not establish
data provenance or detector effectiveness.

## 5. Open the audit notebook

Use `notebooks/00_combined_dataset_audit.ipynb`, the canonical combined entry
point. A root-level copy on GitHub is historical and may differ. Review saved
outputs, or restore artifacts, select the kernel, restart once and Run All.
Do not restart between parts. The combined audit does not train a model.

Original notebooks 01-03 were included in the December 8 publication under
`notebooks/`. They largely appear in the combined notebook and are retained
as individual historical audit components. Prefer the canonical combined copy
for an end-to-end audit; do not use the older root-level copy accidentally.

Notebook 04 defaults to an evidence viewer requiring saved smoke-test artifacts.
Its remote location is `initial-smoke-5-1/`; the preparation copy is in
`notebooks/`. Read the evidence document before enabling deliberate retraining.
The smoke test is not a held-out performance result.

For PDF submission, export saved code and outputs without rerunning training
just to create a PDF. See [submission checks](docs/code_submission_checklist.md).

## 6. Reproduce audit/manifests when needed

Restore matching manifests for normal review. If regenerating, follow this
dependency order, use new output names and update downstream paths explicitly.

| Step | Component / instructions |
| --- | --- |
| Inventory | `src/reliability/data_audit.py`; [findings](docs/data_audit_findings.md) |
| Source matching | `src/reliability/reconciliation.py`; [findings](docs/reconciliation_findings.md) |
| Clock/metadata diagnostics | `timing_audit.py` and `metadata_provenance.py` under `src/reliability/`; [findings](docs/timing_findings.md) |
| Cohorts | `src/reliability/cohort_manifest.py`; EP-1/EP-2 |
| Windows/tails | `src/reliability/window_manifest.py`; EP-3/EP-4 |
| Partitions/CV | `src/reliability/split_manifest.py`; EP-5 |
| Descriptive follow-up | `src/reliability/eda_summary.py`; [interpretation](docs/eda_cleaning_addendum.md) |

Example (output must not already exist):

```powershell
.\.venv\Scripts\python.exe src/reliability/data_audit.py --root data/radio --output results/radio_inventory_new_run.json
```

Each CLI documents arguments through `--help`. The notebook and linked docs
explain parent artifacts. Never overwrite frozen evidence silently, convert
raw units into seconds without support or infer capture IDs from file names.

## 7. Inspect the merged development pipeline

Model and mask modules are on GitHub but may be absent from the older local
preparation folder. From a synchronized checkout with Torch installed:

```powershell
$env:PYTHONPATH = (Resolve-Path .\src).Path
.\.venv\Scripts\python.exe -m reliability.gru_pipeline --help
```

The CLI supports GRU, TCN and row-linear models, grouped CV, calibration and
checkpoint selection. For exact reproduction obtain Nitendra's original
command/configuration, environment, parent manifests and artifact hashes.
No full experiment was reproduced for this documentation task. Output must
be a new directory outside `data/`. The default `best_val_loss` mode differs
from the regularized comparisons' documented `cv_median_epoch` mode.

Marco's `mask_producer.py` command is in the merged
`docs/observable_masks_evidence.md` on GitHub. Its clean-grid export includes
all partitions for accounting; this is not model scoring on test data.
AP-2 remains proposed. Scored-only metrics are not the final abstention
evaluator; final test use still requires frozen choices.

## 8. Record executions

Save commit ID, input/parent hashes, command/configuration, seed, resolved
dependencies, hardware, logs, checkpoints/hashes and limitations. Update
[progress](docs/progress.md) with actual evidence; the
[checklist](planning/checklist.md) is the task-status authority. An ignored,
unshared local result path is not an accessible artifact handoff.
