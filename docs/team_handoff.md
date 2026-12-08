# Final team project handoff

This is the project-wide entry point for Gaurav SS, Nitendra Tiwari and
Marco Gonzalez Ortiz. It covers one shared final submission. Individual
workstream notes and contribution extracts support this handoff; they are
not complete team deliverables by themselves.

The [merged PR/fork contribution inventory](teammate_contribution_inventory.md)
locates both teammates' existing code, Nitendra's written model/results
summary and Marco's report-ready extract. Use this material directly;
separate resending of already merged files is unnecessary. Only the actual
unshared experiment/export artifacts remain to be obtained for verification.

## Shared implementation

| Component | Implementation / evidence | Workstream owner |
| --- | --- | --- |
| Dataset understanding and EDA | Root EDA notebook and `notebooks/00_combined_dataset_audit.ipynb`; audit/reconciliation/timing/summary modules in `src/reliability/` | Gaurav |
| Cohorts, windows, partitions and evaluation definitions | Cohort/window/split modules; [evaluation protocol](evaluation_protocol.md) and [threat model](threat_model.md) | Gaurav |
| Models, training and calibration | `models.py`, `gru_pipeline.py`, `calibration.py`, `model_interface.py` under `src/reliability/` | Nitendra |
| Observable-quality masks | `src/reliability/mask_producer.py`, corresponding tests and producer evidence | Marco |
| Completeness and outcome accounting | `completeness.py`, `outcome_metrics.py`; [abstention policy](abstention_policy.md) | Gaurav |
| Final integrated evaluation | Shared inputs, model scores, masks and full-denominator outcomes; agreements/results still required | Team integration; no new implementation-owner assignment |

Use the shared checkout and [setup guide](../setup.md). The combined checkout
passed 129 tests in the recorded December 8 publication check. Synthetic
tests do not establish real-data detector performance. Later code changes
require checks appropriate to those changes.

## External artifacts

Raw data and large results remain outside Git. Restore the radio subset and
matching audit/cohort/window/split artifacts using the historical
[data-bundle instructions](handoff.md); those instructions describe a dated
snapshot, not completion of the current team study.

Nitendra supplies actual training configurations, resolved environment,
logs, predictions and checkpoints. Marco supplies the mask export and its
checksums. The repository contains their evidence documents, but the actual
external files and access must be checked before final reproduction. Use
their latest committed handoffs, not weekly assignment results as substitutes.

Capability profiles, AP-2 agreement, numerical policy parameters and integrated
evaluation remain explicit gaps. Do not turn file grouping into a claim of
independent captures or treat unscored attacks as absent from evaluation.

## Final deliverables cover the whole team

- **Code:** final shared Python components and relevant tests/dependencies
  from all three workstreams, with setup and accessible artifact provenance.
- **Notebook PDFs:** both canonical project analysis notebooks, plus every
  additional distinct final-project notebook used by any member. See the
  [final code-submission checklist](code_submission_checklist.md).
- **Report:** one assembled team report covering data, related work, all
  implemented methods, supported results, limitations and shared conclusion.
- **PowerPoint:** one assembled team presentation covering the team's approach,
  algorithms, training, evaluation and supported results.
- **Video:** the assembled team presentation, with all three members meeting
  the required speaking participation and total-duration constraints.

The current [report/presentation artifact index](../output/README.md) identifies
Gaurav's contribution files. They await integration with teammate material;
their presence does not mean the final team report, deck or video exists.
Historical weekly-assignment reports and the Assignment 5.1 smoke test may
remain in Git history but are excluded from final uploads by default.

The final assembler incorporates all three contributions, checks the full
course instructions, uploads the required files first, then submits the team
repository URL. This role is a team coordination decision and is not
automatically assigned to Gaurav.
