# Observable-quality mask producer — execution evidence

**Owner:** Marco Gonzalez Ortiz · **Executed:** 2026-12-08 ·
**Classification: CLEAN-GRID MASK EXPORT ONLY.**

This run materializes pre-imputation availability/validity mask records for
the fixed EP-4 window grid. It is the producer-side implementation of the
interface proposed in [the Nitendra↔Marco interface
proposal](integration_interface_nitendra_marco.md) (merged via PR #1). It is
**not** a degradation study, not a policy run, and not a detection or
calibration result. The AP-2 producer contract remains UNAGREED; this module
is a reviewable implementation of the proposed contract.

## 1. What was executed

- `src/reliability/mask_producer.py` built one mask record per planned window
  (4,406 records) from the approved window/split manifests and the read-only
  SQLite snapshot, with input hashes verified before and after construction.
- The canonical feature order and window cap are imported from
  `src/reliability/model_interface.py` (single source of truth with the
  consumer side).
- Full test suite: **121 passed** (107 pre-existing on `main` after PR #1,
  plus 14 new cases in `tests/test_mask_producer.py`, including two
  integration cases that pass producer records through Nitendra's
  `validate_window_input_record`).

## 2. Inputs (hashes recorded in the export header)

| Input | SHA-256 |
| --- | --- |
| `results/window_manifest_ep1_ep4_2026-11-15.json` | `ac641abc5a3e1d37cfa26d0c32d5c36c079993e2b2a4ee8ce3c6605f9c3b5c65` |
| `results/split_manifest_ep1_ep5_2026-11-15.json` | `2a10a1d330f03e271669bf94e8ddb9d6a6c4111bca1a138e637b94edf0be4a66` |
| `data/radio/Lower_Layer_Data.db` | `d76fe7df11379223948e624d0f19bcd5caf744a2b6ce20d1ee2143644199ab64` |

## 3. Command

```bash
python3 -B src/reliability/mask_producer.py \
  --root data/radio \
  --window-manifest results/window_manifest_ep1_ep4_2026-11-15.json \
  --split-manifest results/split_manifest_ep1_ep5_2026-11-15.json \
  --output results/observable_masks_clean_grid_2026-12-08.json \
  --note "Marco clean-grid baseline; producer contract AP-2 unagreed; conformance cross-check in docs/observable_masks_evidence.md"
```

## 4. Output artifact

`results/observable_masks_clean_grid_2026-12-08.json` (11,148,082 bytes,
gitignored; share via the team Drive like other result artifacts) ·
SHA-256 `13dd2693d6636cb2becafc6e50b0950bb2fcca15358caffeca7b2fb645529561`
· schema `marco_mask_export_v1`
· producer source SHA-256
`a6c76698c6ae648e59b9b4d989c18810360c385cf9be4df0c846205b2c4610e3`.

## 5. Results (clean-grid baseline)

| Measure | Value |
| --- | --- |
| Windows | 4,406 (4,332 full + 74 retained tails) |
| Planned report slots | 43,704 — all observed (`report_available` true, 0 false, 0 unknown) |
| Partitions (windows) | train 2,669 · validation 838 · test 899 |
| KPI validity | all 13 canonical features valid at all 43,704 slots (0 known-missing, 0 unknown) |
| Fully valid windows | 4,406 of 4,406 |
| All-missing windows | 0 |

Interface conformance cross-check: **all 4,406 exported records pass
`validate_window_input_record`** from `src/reliability/model_interface.py`
(window IDs, slot-aligned tri-state masks, finite values under valid masks,
canonical exposure order). This is a software conformance check on the clean
grid; it is not an AP-2 sign-off and covers none of the degraded-condition
acceptance cases.

## 6. Semantics proposed for AP-2 sign-off

These mappings are implemented here and need explicit team agreement before
adapters depend on them:

1. A recorded database row whose feature value is NULL or non-finite maps to
   `kpi_valid = False` (known missing/invalid), never `None` (unknown).
2. `report_available` concerns report arrival; a report with a missing KPI
   value remains available (`True`) while that KPI is invalid (`False`).
3. On the clean grid every planned report is observed, so
   `observed_report_count == expected_report_count` by construction.
4. A declared vendor-exposure profile marks structurally unexposed KPIs
   `kpi_valid = False` and supplies **no values** for them (no oracle data
   for measurements a vendor does not expose). Profiles themselves await
   CAP-01/CAP-02.
5. No imputation, no slot shifting, no window dropping; all-missing windows
   would remain in the export with `NO_OBSERVATIONS` semantics on the
   consumer side.

## 7. Limitations

- Clean-grid baseline only: degradation/playback scenarios are parked per
  decision D022 and are not implemented or simulated here.
- The masks state that recorded values are finite; they do not establish
  physical validity, vendor support, or arrival-time behavior (EP-3 defers
  physical-time gates).
- File-group separation remains a provisional source-file benchmark; capture
  independence is unverified (`independence_status` recorded in the export).
- The test partition appears in the export because the mask grid is an
  accounting artifact over all planned windows; it carries no model scores,
  and no test-partition model consumption occurred.
- No policy outcome, threshold, completeness cutoff or detection claim
  follows from this export.

## 8. Next steps

1. Team sign-off on the AP-2 record schema and the semantic mappings in
   §6 (Gaurav + Nitendra + Marco, per the AP-2 §5 gate).
2. The AP-2 §5 example inspection should add the missing acceptance cases
   (known-missing required value, unavailable quality, missing score) once a
   degraded or profiled example exists.
3. Vendor-profile feature-availability table after CAP-01/CAP-02 review.

## 9. AI-assistance note

Drafted and executed with AI assistance (Claude Code) at Marco's direction;
all counts and hashes above were produced by the recorded commands and
verified against the restored manifests.
