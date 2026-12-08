# Research engineering working rules

Read `planning/checklist.md` and `docs/progress.md` before work. Inspect existing
code and documents, select the highest-priority unblocked task, and implement
one manageable task at a time. The checklist is the single task status source.

Gaurav owns threat modeling, evaluation protocol, and abstention policy.
Nitendra owns models and calibration. Marco owns telemetry degradation and
playback. Do not take ownership of their implementations. Document interfaces
as proposals until agreed. Ask Gaurav before changing research scope,
evaluation definitions, or team interfaces.

Prioritize scientific correctness, reproducibility, leakage prevention, and
the seven-week scope. Do not invent data, metadata, results, or novelty. Treat
meeting findings as hypotheses until supported by inspected data/code.
Do not silently change experimental assumptions or tune on held-out tests.
Keep raw data outside Git. Do not rewrite working code without justification.

Use small Python components and meaningful pytest tests when adding code.
Do not create all implementations at once. Record actual test commands and
results. Do not mark tasks complete on code generation alone; require the
task's stated acceptance evidence. Unreviewed research drafts stay in progress.

After meaningful work, update `docs/progress.md`, `docs/decisions.md` as needed,
and `planning/checklist.md`. Record teammate dependencies and a next action.

Begin sessions with: Current milestone; Completed tasks; Next task;
Dependencies/blockers; Expected deliverable.
End sessions with: Files created/modified; Tests executed and results;
Checklist updates; Open questions; Recommended next step.
