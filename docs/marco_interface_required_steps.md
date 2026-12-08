# Marco interface required steps (AP-2 mask producer work plan)

**Owner:** Marco
**Date:** 2026-12-08
**Status:** PROPOSED work plan for Marco's workstream, pending team sign-off
under the AP-2 agreement gate. Nothing in this plan is implemented, agreed or
generated yet. This document records required steps and answers the two
section-6 questions addressed to Marco in Nitendra's integration interface
proposal (PR #1, pending merge). Marco's scope decision of 2026-12-07 sets the
active scope to the integration interface and availability/validity masks
only.

## 1. Scope

Active scope of this plan:

- Produce the AP-2 per-window input records (availability/validity masks) that
  Nitendra's sequence models consume and Gaurav's abstention evaluation
  scores, conforming to the record validator in Nitendra's proposed
  `src/reliability/model_interface.py` (PR #1, pending merge).
- Answer PR #1's section-6 questions Q1 (slot-grid mask feasibility) and Q2
  (per-profile feature availability) — see section 3.

Parked scope:

- Full degradation/playback scenarios (dropped/stale-report experiments,
  ROB-01) remain parked per [docs/decisions.md](decisions.md) D022:
  dropped/stale-report experiments are secondary and need separate
  justification. [planning/checklist.md](../planning/checklist.md) records
  ROB-01 as secondary under D022 with no scenario implementation adopted.
  Reviving that scope requires a separate team decision and justification;
  this document does not revive it. The mask producer defined here emits the
  clean-grid records and masks the interface needs; it does not introduce
  degradation scenario levels, seeds or paired clean/degraded runs.

What this plan is not:

- Not an implemented producer, not an agreed schema, and not a claim that any
  mask or example export exists. Per
  [docs/abstention_input_proposal.md](abstention_input_proposal.md) section 5,
  Gaurav's agreement and the relevant producer's agreement must be recorded
  before any adapter or configured policy depends on these input concepts.

## 2. Inputs reviewed for this plan

- Nitendra's interface proposal `docs/integration_interface_nitendra_marco.md`
  (PR #1, pending merge), including its section-6 sign-off questions.
- Nitendra's validator `src/reliability/model_interface.py` (PR #1, pending
  merge): `CANONICAL_FEATURES`, `validate_feature_order`,
  `validate_window_input_record`, `validate_score_export`.
- Nitendra's handoff evidence `docs/nitendra_handoff_and_validation_evidence.md`
  (PR #1, pending merge): pipeline status, validation-only results,
  test-partition handling.
- [docs/abstention_input_proposal.md](abstention_input_proposal.md) (AP-2
  v0.1, UNAGREED review draft): sections 2, 4 and 5 (agreement gate and
  requested example acceptance cases).
- [src/reliability/completeness.py](../src/reliability/completeness.py) (AP-1
  approved quality subcomponent): tri-state mask semantics and
  QUALITY_UNAVAILABLE behavior.
- [docs/evaluation_protocol.md](evaluation_protocol.md) (EP-1 through EP-6)
  and the fixed manifests it approves: 4,332 full windows plus 74 retained
  tails (4,406 windows, 43,704 primary reports), grouped seed-42 splits with
  primary 24/8/8 train/validation/test groups.
- [docs/decisions.md](decisions.md) D002, D021, D022 and
  [planning/checklist.md](../planning/checklist.md) (CAP-01/CAP-02 not
  started; ROB-01 secondary).
- [initial-smoke-5-1/assignment51_gru.py](../initial-smoke-5-1/assignment51_gru.py):
  the `FEATURES` tuple (lines 33-34) is identical to PR #1's
  `CANONICAL_FEATURES`.

## 3. Answers to PR #1 section-6 questions for Marco

### Q1 — E_w-aligned slot grid and pre-imputation masks

Answer: feasible in principle; confirmed as a plan, not as an implementation.
No blocking obstacle is identified in the fixed window manifest structure or
in the validator contract. The mask producer will be built to conform to
`validate_window_input_record` (PR #1, pending merge) with the record schema
and invariants in section 4 below, specifically:

- Preserve the `E_w`-aligned slot grid `0..E_w-1` for every window, with each
  slot anchored to the ordered `report_references` (`database_rowid` +
  `source_line`) from `window_manifest_ep1_ep4_2026-11-15.json`. Dropped
  report slots keep their index; surviving reports are never shifted left.
- Emit `report_available` and `kpi_valid` as explicit tri-state
  (`True`/`False`/`None`) sequences of length exactly `E_w`, produced before
  any imputation or scaling.
- No oracle repair: dropped or degraded slots are never populated with clean
  values, future observations or harness-only condition labels
  (e.g. `is_degraded_ground_truth` never enters model or policy decision
  fields).
- All-missing windows (`observed_report_count == 0`) are retained in the
  export, never dropped; downstream they carry `attack_score = None` with
  `missing_score_reason = "NO_OBSERVATIONS"`.

This answer is a work plan subject to the AP-2 section-5 sign-off (step 1
below). No mask producer code exists yet on any branch.

### Q2 — per-profile structural feature availability

Answer: blocked on Gaurav's CAP-01/CAP-02. The checklist records CAP-01
(capability evidence) and CAP-02 (restriction-profile review) as not started,
and D022 records that no vendor capability matrix or restriction profile has
been established. Marco cannot truthfully state which of the 13 canonical
features are structurally available under CAP-01/CAP-02 profiles before those
profiles exist, and will not invent capabilities.

Commitment: once CAP-01/CAP-02 define reviewed profiles, Marco will deliver a
per-profile feature-availability table covering the 13 canonical features
(`dlMcs`, `dlBler`, `ulMcs`, `ulBler`, `phr`, `pcmax`, `rsrq`, `sinr`, `rsrp`,
`rssi`, `cqi`, `pucchSnr`, `puschSnr`), marking each feature structurally
exposed or not exposed per profile, consistent with the
`vendor_exposed_features` field of the emitted records. `dlBytes`/`ulBytes`
stay outside the canonical set while their counter/rate semantics remain
unresolved (they are in PR #1's `EXCLUDED_METADATA_FIELDS` and excluded in
[initial-smoke-5-1/assignment51_gru.py](../initial-smoke-5-1/assignment51_gru.py));
if their semantics are later resolved, adding them is a separate interface
change agreed with Nitendra and Gaurav, not a silent addition. This is step 4
below.

## 4. Mask producer record schema and invariants

The producer emits one record per planned window. The schema below is
Nitendra's proposed contract as encoded in `validate_window_input_record`
(PR #1, pending merge); Marco's plan is to conform to it, pending the AP-2
section-5 sign-off.

Record fields:

- `window_id` (`str`): the exact `report_window:<sha256>` ID from
  `window_manifest_ep1_ep4_2026-11-15.json`; never redrawn, renumbered or
  duplicated within a `(model_id, scenario_id, realization_id)` context.
- `expected_report_count` (`int`, `1..10`): `E_w` from the manifest — `10` for
  full windows, `1..9` for the 74 retained tails.
- `report_available`: sequence of `bool | None` of length exactly `E_w`.
  `True` = report arrived and is observable at decision time; `False` =
  planned slot dropped/lost; `None` = arrival status unknown (maps to AP-1
  `QUALITY_UNAVAILABLE` downstream).
- `kpi_valid`: mapping `{feature: sequence of bool | None, length E_w}` for
  all 13 canonical features in fixed order. `True` = observed and valid;
  `False` = known missing/invalid or structurally absent; `None` = validity
  unknown.
- `values`: mapping `{feature: sequence of float | int | None, length E_w}`,
  raw pre-scaling values; non-observed slots carry no usable value.
- `vendor_exposed_features` (optional): ordered subset of the canonical
  features declaring which KPIs the vendor profile structurally exports.

Invariants every emitted record must satisfy (all are enforced by
`validate_window_input_record` unless noted):

1. Slot-grid integrity: `report_available`, every `kpi_valid` sequence and
   every `values` sequence have length exactly `E_w` — no collapsed gaps, no
   re-indexed survivors.
2. Dropped-slot consistency: where `report_available[t]` is `False`, no
   feature may be marked valid at slot `t`.
3. Structural-exposure consistency: a feature absent from
   `vendor_exposed_features` cannot be marked valid anywhere in the window.
4. Valid-means-finite: `kpi_valid[f][t]` is `True` only when `values[f][t]`
   is a finite `int`/`float`.
5. Tri-state masks only: entries are `True`, `False` or `None`.
6. Canonical order: every feature list, including `vendor_exposed_features`,
   preserves the canonical 13-feature order (no silent column permutation).
7. No oracle repair (producer-side rule from the interface proposal's section
   4.2, not machine-checkable): dropped/degraded slots never carry clean test
   values or future observations; harness-only flags stay out of decision
   fields.
8. All-missing windows retained (downstream rule): windows with zero observed
   reports are still emitted; they must surface as `NO_OBSERVATIONS` missing
   scores, never disappear from an export.

Mapping to AP-1 ([src/reliability/completeness.py](../src/reliability/completeness.py)):
`True` means observed-valid, `False` means known missing/invalid, and
`None`/absent metadata means unknown. Any unknown entry in a required KPI's
mask yields `QUALITY_UNAVAILABLE` rather than a completeness fraction;
per-KPI completeness `O_wk/E_wk` and the window minimum `q_w` are computed by
Gaurav's approved helper downstream, not by this producer. Masks always refer
to distinct expected positions and never to imputed or padded values.

## 5. Required steps

### Step 1 — Review and record the AP-2 interface sign-off

Review Nitendra's `docs/integration_interface_nitendra_marco.md` and
`src/reliability/model_interface.py` (both PR #1, pending merge) with Gaurav
and Nitendra; record agreement on input concepts, required/optional KPI set,
validity, position alignment, missing/unknown behavior, score semantics and
partial-input support, per
[docs/abstention_input_proposal.md](abstention_input_proposal.md) section 5.
Record unavailable capabilities explicitly rather than omitting them.

Acceptance criteria:

- A dated sign-off record exists naming who agreed to what, and it references
  the exact agreed revision (PR #1 commit `a59840c` or its merged state on
  `main`) before any adapter depends on the schema.
- No mask-producer adapter work (step 2) starts before that record exists.

### Step 2 — Implement the mask producer conforming to the validator

Implement the producer emitting per-window records per the section-4 schema,
sourcing `window_id`, `report_references` and `expected_report_count` from
the fixed window manifest, with pre-imputation tri-state masks, no oracle
repair, and all-missing windows retained.

Acceptance criteria:

- Every emitted record passes `validate_window_input_record` (PR #1, pending
  merge), including the dropped-slot, unexposed-feature, non-finite-value and
  collapsed-gap rejections.
- The slot grid `0..E_w-1` is preserved with survivors unshifted; the
  canonical 13 features appear in fixed order.
- Output is deterministic (fixed, recorded seeds).
- Tests cover each section-4 invariant, including rejection cases.
- Development runs touch `train`/`validation` windows only; the held-out
  `test` partition (8 primary groups plus one secondary-only group per the
  fixed split) stays untouched.

### Step 3 — Produce the small example export (AP-2 section-5 cases)

Emit a small producer-supplied example covering the five acceptance cases
requested by [docs/abstention_input_proposal.md](abstention_input_proposal.md)
section 5:

1. a full window (`E_w = 10`);
2. a retained tail (`E_w` in `1..9`);
3. a known-missing required value (`kpi_valid` `False` at a required slot);
4. unavailable quality (`None`/unknown mask entries);
5. a missing score (an all-missing window surfacing as `NO_OBSERVATIONS`).

Acceptance criteria:

- The example is inspected against the fixed window manifest; unknown or
  contradictory IDs are rejected, and every planned window in the example is
  preserved with its metadata provenance (no inner-join away).
- The inspection and its outcome are recorded for team review; AP-2 is not
  marked complete on the draft proposal alone.

### Step 4 — Deliver the vendor-profile availability table (after CAP-01/CAP-02)

After Gaurav completes CAP-01 (capability evidence) and CAP-02 (restriction
profile review), deliver the per-profile structural-availability table
committed to in section 3, Q2.

Acceptance criteria:

- Each of the 13 canonical features is marked structurally exposed or not
  exposed per reviewed profile, consistent with the
  `vendor_exposed_features` field the producer emits for that profile.
- Profiles not substantiated by CAP-01 evidence are labeled hypothetical; no
  invented capabilities (per the CAP-01 acceptance rule in
  [planning/checklist.md](../planning/checklist.md)).
- `dlBytes`/`ulBytes` appear only if their counter semantics are resolved and
  a separate interface change is agreed.

### Step 5 — Hand off to Nitendra's pipeline and Gaurav's evaluation

Deliver the validated records to Nitendra's sequence-model input path
(`src/reliability/gru_pipeline.py`, PR #1, pending merge) and the resulting
score export to Gaurav's abstention evaluation.

Acceptance criteria:

- Records are consumed without hidden oracle values; Nitendra's export passes
  `validate_score_export` (PR #1, pending merge) with
  `test_partition_untouched: true` and development scores on `validation`
  only.
- Gaurav's evaluation ledger retains every planned window, carrying
  missing-score/quality status for unscored windows rather than dropping
  them.

Dependencies and blockers:

- Step 1 blocks steps 2-3 (AP-2 section-5 gate); it depends on PR #1 review.
- Step 4 is blocked on CAP-01/CAP-02 (Gaurav, not started as of
  2026-12-08).
- Step 5 depends on steps 2-3; vendor-profile runs additionally depend on
  step 4.

## 6. References

On `main`:

- [docs/abstention_input_proposal.md](abstention_input_proposal.md) — AP-2
  v0.1 proposal, sections 2, 4, 5.
- [docs/abstention_policy.md](abstention_policy.md) — abstention policy and
  quality-input gates.
- [docs/evaluation_protocol.md](evaluation_protocol.md) — EP-1 through EP-6
  (windows, splits, evaluation rules).
- [docs/decisions.md](decisions.md) — D002, D021, D022.
- [src/reliability/completeness.py](../src/reliability/completeness.py) —
  AP-1 tri-state mask semantics and QUALITY_UNAVAILABLE.
- [planning/checklist.md](../planning/checklist.md) — task-status authority
  (CAP-01, CAP-02, ROB-01, WIN-01, SPLIT-01).
- [planning/team_dependencies.md](../planning/team_dependencies.md) — owner
  boundaries for quality metadata and scenario semantics.
- [initial-smoke-5-1/assignment51_gru.py](../initial-smoke-5-1/assignment51_gru.py)
  — original 13-feature `FEATURES` tuple.
- `results/window_manifest_ep1_ep4_2026-11-15.json`,
  `results/split_manifest_ep1_ep5_2026-11-15.json` — fixed manifests.

In PR #1 (pending merge, commit `a59840c`):

- `docs/integration_interface_nitendra_marco.md` — AP-2 interface proposal
  draft v0.1 with the section-6 questions answered above.
- `src/reliability/model_interface.py` — `CANONICAL_FEATURES`,
  `validate_window_input_record`, `validate_score_export`.
- `docs/nitendra_handoff_and_validation_evidence.md` — pipeline, calibration
  and validation evidence.
- `src/reliability/gru_pipeline.py`, `src/reliability/models.py`,
  `src/reliability/calibration.py`, and the three `tests/` files.

## AI-assistance note

Drafted with AI assistance (Claude Code) at Marco's direction; reviewed by
Marco before merge.
