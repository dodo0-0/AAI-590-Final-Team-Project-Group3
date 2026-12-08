# Final code submission: preparation and remaining checks

**Publication update:** The project files were pushed to `main` in commit
`75770f0` on December 8, 2026; GitHub's ref and all 143 tracked blobs were
verified. The merged checkout passed 129 tests. This publishes code/docs and
existing report/PPT files, not notebook PDF exports or a Canvas submission.

Prepared December 8, 2026 from the local README template and Gaurav's supplied
assignment text. The linked Canvas final-project PDF was inaccessible and
not found in the inspected project/Downloads filenames. Its additional
requirements remain **unverified**. This guide does not certify a complete
team submission or assign final assembly to Gaurav.

## README format

The revised root README follows `Instruction-README_GitHub-AAI (12).docx`:
title/course/status, installation, objective, contributors, methods,
technologies, project description/dataset/challenges, license and acknowledgments.
`setup.md` holds detailed execution steps. Status remains **Active**; no
license, interface approval or completed experiment was invented.

## Files prepared for the repository update

Apply `README.md`, `setup.md` and this guide to the current team checkout.
Also include `requirements-training.txt` and `docs/research_scope.md` from
the local workspace: both are referenced by these instructions but were
absent from the earlier inspected remote root/docs listing and are now
published. Newer teammate files were preserved. The supporting inventory script is
`scripts/audit_submission_readiness.py`; progress and checklist changes record
this documentation task. See the publication verification above.

## Required upload order

1. Finish team integration and review the final repository snapshot.
2. Upload PDF exports for all notebook work and raw `.py` files for Python work.
3. Verify the uploaded files, then return to submit the team repository URL:
   https://github.com/dodo0-0/AAI-590-Final-Team-Project-Group3
4. Confirm instructor access to the repository and supporting evidence.

The repository was publicly accessible during inspection. No Canvas upload,
URL submission or access-setting change was performed here. If the UI
permits ZIP uploads, a ZIP can preserve source paths, but do not assume it
replaces the explicitly requested individual `.py` and PDF files.

## Local notebook inventory

Saved outputs were inspected without execution or modification. No saved
error outputs were found in these six notebooks. Execution counters alone
do not establish clean-kernel reproducibility.

| Notebook | Scope | Matching notebook PDF |
| --- | --- | --- |
| `AAI590_Data_Cleaning_EDA.ipynb` | Original EDA; historical temporal assumptions qualified in Markdown | Not found in expected export folder |
| `notebooks/00_combined_dataset_audit.ipynb` | Combined audits and descriptive follow-up | Not found in expected export folder |
| `notebooks/01_dataset_understanding.ipynb` | Original audit component | Not found in expected export folder |
| `notebooks/02_source_database_reconciliation.ipynb` | Original reconciliation component | Not found in expected export folder |
| `notebooks/03_timing_and_metadata_provenance.ipynb` | Original timing component | Not found in expected export folder |
| `notebooks/04_assignment_5_1_gru_smoke.ipynb` | Assignment-only GRU training/evidence viewer | Not found in expected export folder |

Proposed destination: `output/notebook_pdfs/`, with each notebook stem as its
PDF filename. Report PDFs in `output/pdf/` do not substitute for notebook
exports containing code and saved outputs. The assignment says **all notebook
work**: do not silently omit original components because a combined version
exists. Label duplication/history and follow any further instructor directions.

Open each notebook, keep inputs/outputs visible, export to PDF or HTML and
Print/Save as PDF if necessary. Export does not require new training. Inspect
every page for cropped code/tables, missing plots and omitted cells. Retain
the notebook and describe saved-output exports accurately.

GitHub also has a root-level `00_combined_dataset_audit.ipynb`; its 23 nonempty
code cells are all contained in the canonical 24-cell combined notebook.
The two notebook-04 copies (`initial-smoke-5-1/` and `notebooks/`) are
byte-identical. Use the six canonical paths above for the PDF handoff rather
than exporting these additional copies. Teammates must add any newer distinct
notebook work and its PDFs.

## Raw Python files

Use files from the **final team checkout**, preserving relative paths when
packaging. This local preparation workspace has no `.git` directory and
does not yet contain merged model/mask modules.

| Area | Files to include when part of the final project |
| --- | --- |
| Audit/evaluation | `src/reliability/*.py`, including completeness and outcome accounting |
| Nitendra's merged code | `calibration.py`, `gru_pipeline.py`, `model_interface.py`, `models.py` under `src/reliability/` |
| Marco's merged code | `src/reliability/mask_producer.py` |
| Verification | Relevant `tests/*.py` |
| Historical Assignment 5.1 | `initial-smoke-5-1/assignment51_gru.py` and its test, if included in submitted work |
| Supporting code | `.py` scripts used to generate submitted artifacts, with inputs documented |

Do not replace notebook PDFs with exported notebook `.py` files. Reusable
components already have Python source; do not rewrite them unnecessarily.
Exclude data, credentials, environments, caches, bytecode and scratch copies.
Remote cache/bytecode directories were visible at inspection; review tracked
generated files before finalization.

## Final assembler's remaining checks

- [x] Apply README/setup updates to a synchronized checkout without replacing newer team code; main publication verified at 75770f0.
- [ ] Check the complete Canvas final-project instructions; the linked PDF was inaccessible here.
- [ ] Export and visually review all applicable notebook PDFs, including teammate notebooks.
- [ ] Collect final `.py` files, including merged model and mask modules.
- [ ] Run the full appropriate suite in the final environment; record failures and skips. The prior PR review ran only its 13 new tests.
- [ ] Obtain accessible model logs/predictions/checkpoints and mask exports with checksums.
- [ ] Correct or clearly qualify scored-only utility and calibration-fit claims before final results.
- [ ] Keep interfaces, capability profiles and numerical policy parameters pending until actual agreement/evidence exists.
- [ ] Update README status only with supporting evidence; choose a code license by team agreement if desired.
- [ ] Upload files first, then submit the repository URL and verify instructor access.

These are submission checks, not an ownership transfer to Gaurav. Final
assembly needs contributions and artifacts from all three members.
