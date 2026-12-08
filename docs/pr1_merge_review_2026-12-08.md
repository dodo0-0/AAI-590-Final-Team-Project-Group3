# Nitendra PR 1: merge-risk review

Reviewed December 8, 2026. Read-only GitHub review; no merge, approval,
comment, code fix or research/interface approval was performed.

PR: https://github.com/dodo0-0/AAI-590-Final-Team-Project-Group3/pull/1

Reviewed head: a59840ccf4335d07d1af8a8df9a85d3e1d19ccb5.
Base: 0c8c9d39bf653e12856337a44d297dd2b35c6f68.
GitHub reported mergeable=true / mergeable_state=clean at inspection.
The complete changed-file list contains nine added files, 2,288 additions
and zero deletions. Existing notebooks, protocol documents, report and deck
are not changed by this PR. This does not establish runtime or scientific validity.

## Findings and recommended action

1. **Missing execution artifacts.** The handoff document links
   results/model_comparison_2026-12-07/comparison_summary.json and per-model
   validation_predictions.json. The PR adds neither those files nor logs or
   checkpoints; the head's results directory contains only README.md.
   Reported training metrics and the claimed 107-test full-suite run cannot
   be independently verified from this snapshot. Ask Nitendra for a Drive or
   release artifact bundle, checksums, exact commands/configurations and
   training logs/predictions/checkpoints before using the numerical claims.
   Raw data need not be committed. Existing results ignore rules likely
   explain omission, but do not establish where his artifacts actually are.

2. **Scored-only aggregation is not the abstention evaluator.** In
   src/reliability/gru_pipeline.py:488-508, unscored groups are excluded from
   metric support and utility denominators. A synthetic example with one
   correctly classified benign group, one detected attack and one unscored
   attack reports U=1.0; full-denominator U is 0.75 when the unscored attack
   abstains. The helper also has no quality-gated three-outcome decisions.
   Keep this a clean/scored-only diagnostic or correct the integrated
   accounting before applying it to restricted/degraded telemetry. This
   counterexample does not show that his clean validation exports have missing
   scores, and does not invalidate their reported clean discrimination alone.

3. **Calibration/CV estimates require qualifications.** In
   gru_pipeline.py:648-676, each fold's held-out labels select the best epoch;
   those selected predictions then fit temperature and calculate calibrated
   OOF metrics on the same labels. These are development/calibration-fit
   estimates, not an untouched estimate of the full calibrated procedure.
   The fitted temperature is also transferred to a separately trained outer
   model. Validate that transfer and avoid an unconditional generalization
   claim. ECE/NLL conclusions are based on development data, and temperature
   scaling worsens some metrics in the reported table. No held-out test
   contamination was observed in the development-row SQL. Input integrity
   reconstruction/hash checks still inspect global metadata/files, consistent
   with the existing performance-held-out limitation; “100% untouched” is too
   broad if interpreted beyond model-performance use.

4. **Interface remains proposed.** Its document explicitly requests team
   agreement on partial-tail support, score semantics and masks. Merging code
   must not silently approve AP-2 or replace CAP-01/CAP-02 evidence. The
   document discusses filtering observed positions for packed GRU inputs while
   also preserving slot alignment; a missing-data adapter must preserve the
   original expected grid and explicitly agree on any compacted model input.
   The current training loader targets finite clean primary windows, not a
   completed degradation/structural-availability adapter.

Recommendation: request artifact access and resolution/clear qualification
of the accounting and calibration claims before treating this as integrated,
verified research. A merge as explicitly provisional development code is a
separate decision; it does not complete final testing or teammate integration.

## Executed verification

Copied PR additions into ignored results/pr1_review_2026-12-08/snapshot/.
Existing local support modules were copied into that isolated snapshot to
resolve imports. The production src/tests/notebooks were not changed.

The rocm-jupyter interpreter had Torch but no pytest. The first pytest command
failed with No module named pytest. Retried using the existing .venv pytest
package through PYTHONPATH, with no dependency installation:

```powershell
$env:PYTHONPATH=(Resolve-Path 'results/pr1_review_2026-12-08/snapshot/src').Path + ';' + (Resolve-Path '.venv/Lib/site-packages').Path
& 'C:\Users\saiga\miniforge3\envs\rocm-jupyter\python.exe' -m pytest -q -c pyproject.toml -o pythonpath=results/pr1_review_2026-12-08/snapshot/src results/pr1_review_2026-12-08/snapshot/tests
```

Result: **13 passed in 24.38 seconds**. These are the PR's new tests,
including small synthetic training; they do not reproduce the reported
25-epoch dataset experiments or the claimed 107-test full suite.

Also executed:

```powershell
.\.venv\Scripts\python.exe results/pr1_review_2026-12-08/reproduce_missing_score_accounting.py
```

The missing-score counterexample assertions passed; output is
results/pr1_review_2026-12-08/missing_score_counterexample.json.
No real dataset training, final test evaluation or report regeneration ran.
