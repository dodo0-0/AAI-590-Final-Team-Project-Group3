# Workstream milestones

This is a proposed sequence within the course's seven-week limit, not a dated
course calendar. Course start/end dates have not been supplied. Task status
lives only in `checklist.md`; each milestone advances on evidence, not elapsed
time.

Current priority follows [the confirmed scope](../docs/research_scope.md),
D022: vendor-restricted measurement visibility is primary. Shortcut checks
support validity and report degradation is secondary; neither replaces
restriction evidence and protocol review.

| Milestone | Objective and deliverable | Exit gate |
| --- | --- | --- |
| M1: Setup, evidence and threats | Verified development setup, dataset inventory, validated schema/run provenance, reviewed threat model | Resolve or explicitly bound run/date uncertainty; Gaurav reviews threat assumptions |
| M2: Evaluation contract | Reviewed evaluation protocol and small audit/evaluation utilities with pytest coverage | Agree grouping, development/test split, feature eligibility, metric aggregation and undefined metrics before comparison |
| M3: Telemetry restrictions | Evidence inventory and reviewed feasible restriction profiles/comparisons; shortcut checks support validity | Source-backed capability claims or explicit hypothetical labels; Gaurav reviews profiles and required-input handling with producers before experiments |
| M4: Selective prediction | Reviewed abstention specification, simple telemetry-quality/policy code and tests | Agree inputs and reason codes; select thresholds using validation only; account for abstained attacks |
| M5: Restricted-visibility reliability | Reviewed paired comparisons under justified measurement profiles; optional report degradation separately justified | Common evaluation units, Nitendra outputs, agreed availability representation, coverage/unresolved attacks and uncertainty limitations; no unverified vendor claims |
| M6: Report and reproducibility handoff | Capstone-ready methods, results, limitations and reproduction instructions | Claims traced to artifacts; documented commands/configuration reproduce supported analyses; Gaurav reviews final material |

Avoid a new model training framework, full O-RAN simulator, or dashboard.
Dataset availability and independent benign-run support determine which
comparisons are feasible; reduced scope requires Gaurav's decision.
