# Teammate contributions recovered from merged PRs and forks

Checked December 8, 2026 against team main `2a60cf0`, PRs 1-3 and every
visible branch head in the Nitendra08 and mgonzalezo forks. All **14 files**
contributed by those PRs are present on main with the exact same Git blob IDs.
The team already has their committed code and documents; a separate resend
of those files is unnecessary.

## Nitendra: PR 1

Available on the shared repository:

- `src/reliability/models.py`: custom GRU, TCN and row-linear classifiers.
- `src/reliability/gru_pipeline.py`: training-only scaling, grouped CV,
  epoch/loss tracking, checkpoints, score exports and development evaluation.
- `src/reliability/calibration.py`: temperature scaling, ranking/calibration
  metrics and threshold-selection helper.
- `src/reliability/model_interface.py`: proposed feature/mask/score contract.
- `tests/test_calibration.py`, `test_gru_pipeline.py` and `test_model_interface.py`.

His [handoff and validation evidence](https://github.com/dodo0-0/AAI-590-Final-Team-Project-Group3/blob/2a60cf01b7553942adf5a02ecd59de9f1e63e12c/docs/nitendra_handoff_and_validation_evidence.md)
contains model configurations, a five-run comparison table, learning-behavior
notes, calibration summaries, per-category/tail diagnostics and limitations.
This is existing written source material for the team's model/method/results
sections, even though it is not a finished report extract or slide deck.
Its numerical results are teammate-reported; the underlying run files were
not available in the inspected GitHub locations for independent verification.

The [interface proposal](https://github.com/dodo0-0/AAI-590-Final-Team-Project-Group3/blob/2a60cf01b7553942adf5a02ecd59de9f1e63e12c/docs/integration_interface_nitendra_marco.md)
specifies feature order, window/position identifiers, lengths, masks, missing
scores and export fields. It explicitly requires agreement; merging does not
approve AP-2. Retain the previously recorded scored-only accounting and
calibration-fit limitations before using its helpers as the final evaluator.

## Marco: PRs 2 and 3

Available on the shared repository:

- `src/reliability/mask_producer.py`: clean-grid availability/validity records,
  declared structural-exposure handling, input hashes and retained window grid.
- `tests/test_mask_producer.py`: producer and interface-conformance checks.
- `docs/marco_interface_required_steps.md`: earlier proposed work plan.
- `docs/observable_masks_evidence.md`: later execution command, input/output
  hashes, clean-grid counts and explicit limits.
- `docs/marco_contribution_extract.md`: **report-ready methodology and results
  paragraphs**, with instructions for inserting them into the team report.

Use [Marco's contribution extract](https://github.com/dodo0-0/AAI-590-Final-Team-Project-Group3/blob/2a60cf01b7553942adf5a02ecd59de9f1e63e12c/docs/marco_contribution_extract.md)
and [execution evidence](https://github.com/dodo0-0/AAI-590-Final-Team-Project-Group3/blob/2a60cf01b7553942adf5a02ecd59de9f1e63e12c/docs/observable_masks_evidence.md)
for his team-report/presentation material. The documented run covers 4,406
clean-grid windows. It is not a degradation study, detection-performance
result or integrated abstention-policy run. The earlier plan's statements
about no implementation describe that plan's stage; the later producer/code
and execution document establish the newer committed state. AP-2 remains
unagreed, and the actual exported JSON was not found in GitHub artifacts.

## Fork/branch and artifact checks

| Source | Checked branch heads | Finding |
| --- | --- | --- |
| Nitendra08 fork | `main` and `nitendra-model-pipeline`, both `a59840c` | Same committed work as merged PR 1; no newer branch contents found |
| mgonzalezo fork | `main` at `0c8c9d3`; `marco/required-steps` at `a1cfec5`; `marco/observable-masks` at `075f9da` | Work is on the feature branches, not the older fork main; PRs 2 and 3 brought it into the team repository |

Recursive trees were complete (not truncated). Both forks have no GitHub
releases and zero Actions artifacts. PR issue/inline comment lists were empty.
No additional teammate notebooks, Word/PDF reports or PowerPoint files were
found in the inspected fork branches. Their notebook files are inherited
project/audit/assignment copies, not new model/mask notebooks.

The final notebook PDF list therefore remains the canonical EDA notebook and
combined audit, plus any distinct final-project notebooks later supplied.
The teammates' actual Python work belongs in the raw `.py` submission.

## What is genuinely absent from the inspected GitHub locations

- Nitendra's referenced `results/model_comparison_2026-12-07/` directory,
  including comparison JSON, full per-epoch logs, predictions and checkpoints.
- Marco's referenced `results/observable_masks_clean_grid_2026-12-08.json`.
- Standalone teammate slides or recordings; the committed documents can be
  used to prepare the team deck, but do not constitute recorded presentations.

These files may exist on teammates' machines or Drive; their absence from
GitHub does not prove they were never generated. Ask only for these actual
missing artifacts or access, rather than asking them to resend already merged
code or create another write-up of documented work. Do not substitute old
Assignment 5.1 smoke results for the model-development evidence.

No new experiments were run for this inventory. The earlier merged-checkout
test result remains 129 passed. The inventory verifies committed file
availability, not every reported empirical metric. Machine-readable evidence:
`results/readme_submission_2026-12-08/teammate_fork_inventory.json` (local,
ignored verification record).
