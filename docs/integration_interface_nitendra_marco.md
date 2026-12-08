# Integration Interface Proposal: Nitendra ↔ Marco & Gaurav (AP-2 Alignment)

**Status:** PROPOSED INTERFACE FOR TEAM AGREEMENT (Draft v0.1 — Nitendra workstream)  
**Scope:** Aligns Nitendra's temporal sequence models (starting from the Assignment 5.1 GRU), Marco's E2 degradation/playback and quality-mask producer, and Gaurav's approved EP-1–EP-6 / AP-1 evaluation and abstention pipeline.

> [!NOTE]
> Per [docs/decisions.md](decisions.md) (D002, D021) and [docs/abstention_input_proposal.md](abstention_input_proposal.md), this is a **proposed producer/consumer contract** for joint review and sign-off with Marco and Gaurav before locking downstream adapters.

---

## 1. Summary of Proposed Contract

| Contract Element | Proposed Specification | Owner / Alignment |
| --- | --- | --- |
| **Window identity** | Gaurav's `window_id` (`report_window:<sha256>`) from `window_manifest_ep1_ep4_2026-11-15.json` | Fixed by Gaurav; preserved unchanged by Marco & Nitendra |
| **Position alignment** | Ordered `report_references` (`database_rowid`, `source_line`) of length `E_w` (`expected_report_count`, `1..10`) | Never drop/re-index missing positions; align slots `0..E_w-1` |
| **Feature names & order** | Canonical 13-feature tuple `FEATURE_NAMES` (indices `0..12`, `float32` after scaling) | Nitendra defines order; Marco emits matching columns/masks |
| **Sequence lengths** | `expected_report_count` (`E_w` in `1..10`), `observed_report_count` (`0..E_w`), `min_supported_length` | Model declares short-window support (`1..10` for packed GRU) |
| **Availability & validity masks** | 3 distinct masks: `report_available` `(B, T)`, `kpi_valid` `(B, T, F)` (`True/False/None`), `vendor_exposed_mask` `(F,)` | Marco populates pre-imputation masks; Nitendra consumes without hidden oracle clean values |
| **Score export** | Finite `attack_score` increasing with attack evidence (`calibrated_probability` in `[0,1]`), plus `raw_logit`, `score_type`, `missing_score_reason`, and provenance hashes | Nitendra exports to Gaurav's evaluation/abstention pipeline |

---

## 2. Canonical Feature Names and Tensor Order

All sequence models consuming the current radio telemetry use the exact 13-feature ordered tuple from [initial-smoke-5-1/assignment51_gru.py](../initial-smoke-5-1/assignment51_gru.py):

| Index | Feature Name | Domain / Role | Excluded From Model Input (Audit/Quality Metadata Only) |
| ---: | --- | --- | --- |
| 0 | `dlMcs` | Downlink modulation & coding scheme | `timestamp` (raw clock, EP-3) |
| 1 | `dlBler` | Downlink block error rate | `cellid`, `ue_id`, `rnti` (identity metadata) |
| 2 | `ulMcs` | Uplink modulation & coding scheme | `in_sync` (quality/sync metadata) |
| 3 | `ulBler` | Uplink block error rate | `traffic_type`, `attack_category`, `attack_subcategory` (labels) |
| 4 | `phr` | Power headroom report | `ri`, `pmi` (constant / unresolved schema variants) |
| 5 | `pcmax` | Configured max UE Tx power | `dlBytes`, `ulBytes` (unresolved counter/rate semantics) |
| 6 | `rsrq` | Reference signal received quality | `database_rowid`, `source_path`, `source_line`, `provisional_group_id` |
| 7 | `sinr` | Signal-to-interference-plus-noise ratio | |
| 8 | `rsrp` | Reference signal received power | |
| 9 | `rssi` | Received signal strength indicator | |
| 10 | `cqi` | Channel quality indicator | |
| 11 | `pucchSnr` | PUCCH signal-to-noise ratio | |
| 12 | `puschSnr` | PUSCH signal-to-noise ratio | |

**Key rules for Marco & Gaurav:**
1. **Fixed order, no silent column permutation:** Tensor axis `-1` always maps indices `0..12` to `FEATURE_NAMES` above.
2. **Vendor-restricted profiles (D022):** When a vendor capability profile exposes only a subset of KPIs (e.g., downlink-only), **do not silently drop/renumber columns** without changing `model_id` and `required_kpis`. Either:
   - Supply a declared reduced-input model trained strictly on that vendor's exposed feature list (`active_features`), or
   - Set `vendor_exposed_mask[f] = False` for structurally unexposed KPIs so Gaurav's policy handles structural unavailability explicitly rather than mistaking it for transient report loss.

---

## 3. Window IDs and Sequence Lengths

### 3.1 Identifiers
Every input batch record and output prediction record must carry:
- `window_id` (`str`): Exact ID from `window_manifest_ep1_ep4_2026-11-15.json` (`report_window:<sha256>`).
- `position_ids` (`list[str]` or `list[int]`): Ordered `database_rowid`s of length `E_w` (`expected_report_count`) matching `window["report_references"]`.
- **Context key for degraded/multi-scenario runs:** `(window_id, model_id, scenario_id, realization_id)`. Uniqueness is enforced per context key; no duplicate `window_id` within one `(model_id, scenario_id, realization_id)` export.

### 3.2 Sequence Length Semantics (`T_max = 10`)
Under EP-4, `T_max = 10`. A window has **two distinct length quantities** that Marco and Nitendra must keep separate:

1. **`expected_report_count` (`E_w`, integer in `1..10`):**
   - Clean planned length from Gaurav's window manifest (`10` for full windows; `1..9` for the 74 retained partial tails).
   - Used as the **AP-1 completeness denominator** (`q_w = min_k O_wk / E_w`).
2. **`observed_report_count` (`L_obs`, integer in `0..E_w`):**
   - Number of planned report positions in `0..E_w-1` where a report actually arrived (`report_available[t] == True`).
   - Used by the GRU's `pack_padded_sequence` (after filtering/retaining only observed positions or passing explicit mask) when `L_obs >= min_supported_length`.
   - **Critical rule:** If `L_obs == 0` (e.g., Marco's burst drop wipes out all reports in a window), the window **must still be emitted** with `attack_score = None` and `missing_score_reason = "NO_OBSERVATIONS"`. Never drop all-missing windows from the export.

### 3.3 Partial Tail & Short-Window Support
- The packed GRU (`GRUBinaryClassifier`) technically accepts any sequence length `1..10` (`min_supported_length = 1`, `supports_partial_windows = True`), because `pack_padded_sequence` excludes zero-padded slots `>= L_obs` from recurrent updates.
- However, if an operating configuration requires `E_w >= min_supported_length` (e.g., requiring `min_supported_length = 10` or `min_supported_length = 3` for stability), any window with `E_w < min_supported_length` or `L_obs < min_supported_length` is tagged `SHORT_WINDOW` rather than silently padded to 10.

---

## 4. Availability and Validity Masks (Inputs Needed from Marco)

To prevent padding, missing values, dropped reports, and structural vendor restrictions from being confused, Marco's playback/degradation adapter should provide **explicit pre-imputation masks** aligned to `(B, T_max)` / `(B, T_max, F)` where `T_max = 10` and `F = 13`:

### 4.1 Three-Layer Mask Hierarchy

1. **Grid Mask (`grid_mask`: `bool`, shape `(B, T_max)`):**
   - `True` for slots `0 <= t < expected_report_count` (`E_w`).
   - `False` for tail-batching padding slots `t >= E_w`.
   - *Rule:* Padding slots (`grid_mask == False`) are never counted in `O_wk`, `E_w`, scaler statistics, or recurrent steps.

2. **Report Availability Mask (`report_available`: `bool | None`, shape `(B, T_max)`):**
   - `True`: Report at expected slot `t` arrived and is observable at decision time.
   - `False`: Planned report slot `t` was dropped/lost (e.g., E2 packet drop, reduced reporting rate) — **slot remains in place; remaining reports are NOT shifted left without preserving slot index**.
   - `None`: Report arrival status is unknown (unavailable metadata -> maps to AP-1 `QUALITY_UNAVAILABLE`).

3. **KPI Validity Mask (`kpi_valid`: `bool | None`, shape `(B, T_max, F)`):**
   - Matches AP-1 (`src/reliability/completeness.py`) exact tri-state semantics **before any scaling or imputation**:
     - `True`: Feature `f` at slot `t` is observed and finite/valid (`math.isfinite(val)` and within agreed type/validity contract).
     - `False`: Feature `f` at slot `t` is known missing, non-finite, corrupted, sentinel, or structurally absent (`report_available[t] == False` implies `kpi_valid[t, :] == False` when loss is known).
     - `None`: Validity metadata is unknown/unobservable at decision time.

4. **Structural Vendor Exposure (`vendor_exposed_features`: `list[str]` or `bool` mask of shape `(F,)`):**
   - Declares which KPIs the emulated vendor RIC/E2 node structurally exports (`True`) vs never exposes (`False`).

### 4.2 Causal & Non-Oracle Rules for Marco → Nitendra
- **No oracle repair:** Marco must never populate dropped or degraded slots with clean test values or future observations, and must never pass oracle injection flags (`is_degraded_ground_truth`) into model/policy decision fields.
- **Staleness / repeated reports:** If Marco simulates stale telemetry by repeating an earlier report value, `kpi_valid` alone may remain `True` (constancy is not proof of staleness); any staleness indicator passed to abstention must be documented as causally observable at decision time (e.g., report age / sequence gap if clocks are approved).
- **Explicit missing-value handling inside Nitendra's model:**
  - On **clean primary data** (verified `nonfinite = 0` across train and validation), all `kpi_valid` entries within `0..E_w-1` are `True`; any unexpected non-finite value raises `ValueError` rather than silently imputing.
  - On **degraded/partially missing KPIs** (if partial-KPI scoring is enabled in a later agreed experiment), missing slots must never be silently filled with raw `0.0` before standardization (since `0.0` can be an extreme out-of-distribution value like `rsrp=0` or `dlMcs=0`); instead, either pass only observed reports (`report_available == True` when all required KPIs are valid) or apply train-mean imputation *only* paired with an explicit binary mask channel after joint agreement with Gaurav.

---

## 5. Model Output & Score Export Schema (Nitendra → Gaurav)

Each model evaluation run exports a deterministic JSON artifact containing:

1. **Run & Provenance Header:**
   - `schema_version`: `"nitendra_score_export_v1"`
   - `model_id`, `model_family` (e.g., `"GRUBinaryClassifier"`), `feature_names` (exact ordered tuple)
   - `min_supported_length`, `supports_partial_windows`
   - `score_type`: `"calibrated_probability"` (or `"raw_logit"`)
   - `score_direction`: `"higher_is_more_attack"`
   - `calibrator`: method (`"temperature_scaling"`), fit split (`"train_cv_oof"`), fitted parameter(s) (`temperature`)
   - `partition_evaluated`: `"validation"` (or `"train_cv_oof"`; never `"test"` during development)
   - `test_partition_untouched`: `true`
   - `independence_limitation`: `"provisional source-file groups; capture independence unverified"`
   - `parent_sha256`, `config_sha256`, `checkpoint_sha256`, `code_sha256`

2. **Per-Window Predictions (`window_predictions`, sorted by `window_id`):**
   - `window_id` (`str`)
   - `provisional_group_id` (`str`)
   - `partition` (`str`)
   - `expected_report_count` (`int`, `1..10`)
   - `observed_report_count` (`int`, `0..E_w`)
   - `is_partial` (`bool`)
   - `raw_logit` (`float | None`)
   - `raw_probability` (`float | None`, `sigmoid(raw_logit)`)
   - `attack_score` (`float | None`, calibrated probability used by Gaurav's `tau` threshold)
   - `missing_score_reason` (`None | "NO_OBSERVATIONS" | "SHORT_WINDOW" | "MISSING_REQUIRED_KPI" | "INVALID_SCORE"`)

3. **Assessment-Level Summary (`file_proxy_predictions`, EP-6 max window score):**
   - `provisional_group_id` (`str`)
   - `file_proxy_score` (`float | None`, `max` of finite child `attack_score`s; `None` if zero scored children)
   - `scored_window_count` / `planned_window_count` (`scored_window_fraction`)

---

## 6. Questions for Marco & Gaurav Sign-Off

1. **Marco:** Can your degradation/playback generator preserve the `E_w`-aligned slot grid (`0..E_w-1`) and emit `report_available` + `kpi_valid` (`True`/`False`/`None`) pre-imputation masks without shifting surviving reports or leaking clean oracle values?
2. **Marco:** Which of the 13 `FEATURE_NAMES` (and `dlBytes`/`ulBytes`, if counter semantics are resolved) are structurally available under each target vendor profile (CAP-01/CAP-02)?
3. **Gaurav:** Confirm whether the packed GRU's `supports_partial_windows = True` (`min_supported_length = 1`) is accepted for retained tails, or whether you also want a `min_supported_length = 10` (`SHORT_WINDOW` abstention on tails) baseline comparison.
4. **Gaurav:** Confirm `"calibrated_probability"` from train-OOF temperature scaling as the primary `attack_score` field for AP-2 / EP-6 threshold selection.
