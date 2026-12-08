# Results and Conclusion draft review notes

Prepared December 3, 2026 for the weekly submission. This is an assignment
draft, not a research approval, final result or reassignment of team work.
Gaurav confirmed that no newer teammate model/evaluation results are available.
The earlier Assignment 4.1 literature draft and Assignment 5.1 demonstration
remain submission support; their existence does not expand his project role.

## Deliverables and format

- Editable manuscript: docs/results_and_conclusion_draft.md.
- Current submission PDF: output/pdf/AAI590_Results_and_Conclusion_Draft_References_Updated.pdf.
- Rebuild utility: scripts/build_results_conclusion_draft.py.
- Local validation/render evidence: results/results_conclusion_draft_2026-12-03/.

The three-page PDF follows the retained template's Letter page, 0.75-inch
side margins, two 240-point body columns and 24-point gutter. It includes the
existing project title/subtitle and supplied member names. The manuscript
uses Sections 5 Results and 6 Conclusion, plus a References section.
It is a standalone section draft, not a populated full capstone report.

## Assignment coverage

| Rubric question | Draft treatment and evidence limit |
| --- | --- |
| Learning effectiveness and loss/accuracy curves | Section 5.3 reports the actual epoch loss and checkpoint. Figure 1 is one observation, with no fabricated curve; accuracy, convergence and over/underfitting remain unassessed. |
| Support for the research hypothesis | Section 5.1 states that the vendor-restriction hypothesis is unresolved; no comparison has been executed. |
| Application implications | Section 5.4 discusses errors, abstention and coverage without claiming operational effectiveness. |
| System experience, delays and bugs | No deployed workflow or latency/bug benchmark exists. The 0.305-second optimization loop is explicitly not inference latency. |
| Main goal and performance relative to it | Conclusion distinguishes pipeline feasibility from the unanswered restricted-visibility goal. |
| Significant or unexpected findings | Cohort provenance and variable file-specific BLER associations are observed findings; no unexpected model performance is claimed. |
| Future work and production requirements | Section 5.5 and Conclusion describe pending capability evidence, model/policy integration, learning histories, supported evaluation and deployment testing. No architecture or setting is newly approved. |

**Rubric gap:** Existing work demonstrates data/evaluation infrastructure and
one optimization run, but not significant comparative model evaluation or
optimization progress. This draft cannot honestly substitute for missing
validation/test experiments. Replace the pending-result notes with measured
team outputs before the final report. No submission score or instructor
acceptance is guaranteed by these files.

## Verification and reproducibility

The build checks the actual November 24 JSON/JSONL, trained checkpoint and
source-code hashes, three parent manifests and all 50 raw input hashes. It
preserves existing source modules and notebooks. PDF checks verify key result
text, title/member names and text bounds. All three pages were rendered and
visually reviewed. No new training, inference, tuning or held-out scoring
was performed for this December 3 draft. The 102 passing tests are the
recorded November 24 result, not a new test execution.

Rebuild from the project root with the optional report libraries available:

```powershell
$env:PYTHONPATH = 'results/report_dependencies'
.\.venv\Scripts\python.exe scripts/build_results_conclusion_draft.py
```

PDF libraries were downloaded into ignored results/report_dependencies,
separate from the training environment. Versions are recorded in validation.json.
Rebuilding resets visual-review status until the latest pages are inspected.
Do not commit that dependency directory, raw data or checkpoints.

## Review before submission

Review the hypothesis wording as provisional and confirm the instructor accepts
a progress draft with pending evaluation. Check the team document for any
later results; none were supplied in this session. Local code/artifact pointers
are retained only in these review notes. The submission cites the actual
GitHub repository as software, using its owner handle and verified revision.
No external performance comparisons were added. Submission, upload and sharing have not
been performed. Team responsibilities and pending protocol/policy gates stay
unchanged; further work needs the existing agreements.


## Internal evidence traceability

The following local records support editorial verification only. They are not
bibliography entries in the submission. Own experimental observations are
reported as results; the repository citation identifies the software and
documentation at inspected commit 0c8c9d39bf653e12856337a44d297dd2b35c6f68.
GitHub README, main-commit metadata, recursive tree and the published
initial-smoke-5-1/ASSIGNMENT_5_1_EVIDENCE.md were inspected through the GitHub
connector. The latter contains the recorded training loss and 102-test count.
The repository's published folder layout differs from this local workspace;
no unverified docs/ or notebooks/ file URLs are cited. The first PDF was locked
for writing, so the corrected deliverable has a distinct filename.


E1. docs/eda_cleaning_addendum.md; results/eda_summary_2026-11-24.json; docs/reconciliation_findings.md.

E2. results/window_manifest_ep1_ep4_2026-11-15.json; results/split_manifest_ep1_ep5_2026-11-15.json.

E3. docs/ASSIGNMENT_5_1_EVIDENCE.md; results/assignment_5_1_gru_smoke_2026-11-24/training_evidence.json; training_log.jsonl and checkpoint_epoch_final.pt in the same directory; results/assignment_5_1_notebook_validation_2026-11-24.json. Training evidence is dated November 24, not a new December 3 experiment.

E4. docs/evaluation_protocol.md; docs/abstention_policy.md; planning/checklist.md. Policy and capability gates remain pending as documented.
