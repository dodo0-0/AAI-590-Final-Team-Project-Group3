"""Proposed Nitendra <-> Marco & Gaurav integration interface (AP-2 alignment).

Defines the canonical 13-feature order, sequence-length semantics, pre-imputation
availability/validity masks, missing-score reasons, and score export validators.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import math

INTERFACE_VERSION = "nitendra_score_export_v1"

# Canonical ordered radio KPI inputs shared across training, calibration, and
# Marco's degradation/playback interface. Excludes IDs, clocks, labels, constants
# (ri/pmi/cellid/in_sync), and unresolved byte counters (dlBytes/ulBytes).
CANONICAL_FEATURES: tuple[str, ...] = (
    "dlMcs",
    "dlBler",
    "ulMcs",
    "ulBler",
    "phr",
    "pcmax",
    "rsrq",
    "sinr",
    "rsrp",
    "rssi",
    "cqi",
    "pucchSnr",
    "puschSnr",
)

EXCLUDED_METADATA_FIELDS: frozenset[str] = frozenset({
    "database_rowid",
    "source_path",
    "source_line",
    "provisional_group_id",
    "timestamp",
    "cellid",
    "ue_id",
    "rnti",
    "in_sync",
    "ri",
    "pmi",
    "pmi_0",
    "pmi_1",
    "dlBytes",
    "ulBytes",
    "traffic_type",
    "attack_category",
    "attack_subcategory",
})

MAX_WINDOW_REPORTS = 10

MISSING_SCORE_REASONS: frozenset[str] = frozenset({
    "NO_OBSERVATIONS",
    "SHORT_WINDOW",
    "MISSING_REQUIRED_KPI",
    "INVALID_SCORE",
})


def validate_feature_order(feature_names: Sequence[str]) -> tuple[str, ...]:
    """Verify feature names match an allowed ordered subset without metadata leakage."""
    names = tuple(feature_names)
    if not names:
        raise ValueError("feature_names must be nonempty")
    if len(set(names)) != len(names):
        raise ValueError("Duplicate feature names")
    leaked = set(names) & EXCLUDED_METADATA_FIELDS
    if leaked:
        raise ValueError(f"Excluded metadata/label fields cannot be model features: {sorted(leaked)}")
    unknown = set(names) - set(CANONICAL_FEATURES)
    if unknown:
        raise ValueError(f"Unrecognized feature names outside canonical radio set: {sorted(unknown)}")
    canonical_indices = [CANONICAL_FEATURES.index(name) for name in names]
    if canonical_indices != sorted(canonical_indices):
        raise ValueError("feature_names must preserve canonical feature order")
    return names


def validate_window_input_record(
    record: Mapping,
    feature_names: Sequence[str] = CANONICAL_FEATURES,
    max_reports: int = MAX_WINDOW_REPORTS,
) -> dict:
    """Validate one Marco-style degraded/clean window input against AP-1/EP-4 rules.

    Expected keys:
      - window_id: nonempty str
      - expected_report_count: int in 1..max_reports
      - report_available: sequence of bool|None of length expected_report_count
      - kpi_valid: mapping {feature_name: sequence of bool|None of length expected_report_count}
      - values: mapping {feature_name: sequence of float|int|None of length expected_report_count}
      - vendor_exposed_features (optional): sequence of feature names
    """
    ordered_features = validate_feature_order(feature_names)
    window_id = record.get("window_id")
    if not isinstance(window_id, str) or not window_id:
        raise ValueError("window_id must be a nonempty string")

    expected_count = record.get("expected_report_count")
    if type(expected_count) is not int or not (1 <= expected_count <= max_reports):
        raise ValueError(f"expected_report_count must be an integer in 1..{max_reports}")

    report_available = record.get("report_available")
    if not isinstance(report_available, Sequence) or isinstance(report_available, (str, bytes)):
        raise ValueError("report_available must be a sequence")
    if len(report_available) != expected_count:
        raise ValueError("report_available length must equal expected_report_count (no collapsed gaps)")
    for flag in report_available:
        if flag is not None and type(flag) is not bool:
            raise ValueError("report_available entries must be bool or None")

    kpi_valid = record.get("kpi_valid")
    values = record.get("values")
    if not isinstance(kpi_valid, Mapping) or not isinstance(values, Mapping):
        raise ValueError("kpi_valid and values must be mappings keyed by feature name")

    exposed = record.get("vendor_exposed_features", ordered_features)
    exposed_set = set(validate_feature_order(exposed))

    observed_slots = 0
    all_required_valid_slots = 0
    for slot in range(expected_count):
        slot_avail = report_available[slot]
        if slot_avail is True:
            observed_slots += 1
        slot_all_kpis_valid = slot_avail is True
        for feat in ordered_features:
            if feat not in kpi_valid or feat not in values:
                raise ValueError(f"Missing feature entry in record: {feat}")
            mask_seq = kpi_valid[feat]
            val_seq = values[feat]
            if len(mask_seq) != expected_count or len(val_seq) != expected_count:
                raise ValueError(f"Feature {feat} length must equal expected_report_count")
            m = mask_seq[slot]
            v = val_seq[slot]
            if m is not None and type(m) is not bool:
                raise ValueError(f"kpi_valid[{feat}][{slot}] must be bool or None")
            if feat not in exposed_set and m is True:
                raise ValueError(f"Unexposed feature {feat} cannot be marked valid")
            if slot_avail is False and m is True:
                raise ValueError(f"Dropped report slot {slot} cannot mark {feat} valid")
            if m is True:
                if type(v) not in (int, float) or not math.isfinite(v):
                    raise ValueError(f"Valid mask True requires finite numeric value for {feat}[{slot}]")
            else:
                slot_all_kpis_valid = False
        if slot_all_kpis_valid:
            all_required_valid_slots += 1

    return {
        "window_id": window_id,
        "expected_report_count": expected_count,
        "observed_report_count": observed_slots,
        "fully_valid_report_count": all_required_valid_slots,
        "unknown_report_mask_count": sum(1 for flag in report_available if flag is None),
        "vendor_exposed_features": tuple(f for f in ordered_features if f in exposed_set),
    }


def validate_score_export(export: Mapping, expected_window_ids: Sequence[str]) -> dict:
    """Validate Nitendra -> Gaurav score export completeness and contract invariants."""
    if export.get("schema_version") != INTERFACE_VERSION:
        raise ValueError(f"Unsupported schema_version: {export.get('schema_version')}")
    if export.get("score_direction") != "higher_is_more_attack":
        raise ValueError("score_direction must be 'higher_is_more_attack'")
    if export.get("test_partition_untouched") is not True:
        raise ValueError("Development score exports must declare test_partition_untouched=True")
    validate_feature_order(export.get("feature_names", ()))

    preds = export.get("window_predictions")
    if not isinstance(preds, Sequence):
        raise ValueError("window_predictions must be a sequence")

    seen_ids = []
    scored_count = 0
    missing_reasons: dict[str, int] = {}
    for item in preds:
        wid = item.get("window_id")
        if not isinstance(wid, str) or not wid:
            raise ValueError("Prediction missing valid window_id")
        seen_ids.append(wid)
        score = item.get("attack_score")
        reason = item.get("missing_score_reason")
        if score is None:
            if reason not in MISSING_SCORE_REASONS:
                raise ValueError(f"Missing score for {wid} requires valid missing_score_reason")
            missing_reasons[reason] = missing_reasons.get(reason, 0) + 1
        else:
            if type(score) not in (int, float) or not math.isfinite(score):
                raise ValueError(f"Non-finite attack_score for {wid}")
            if reason is not None:
                raise ValueError(f"Scored window {wid} must have missing_score_reason=None")
            if export.get("score_type") == "calibrated_probability" and not (0.0 <= score <= 1.0):
                raise ValueError(f"Probability score for {wid} out of [0, 1]: {score}")
            scored_count += 1

    if len(set(seen_ids)) != len(seen_ids):
        raise ValueError("Duplicate window_id in window_predictions")
    if set(seen_ids) != set(expected_window_ids):
        raise ValueError("Exported window_predictions do not match planned window_ids")

    return {
        "planned_windows": len(expected_window_ids),
        "scored_windows": scored_count,
        "unscored_windows": len(expected_window_ids) - scored_count,
        "missing_reasons": missing_reasons,
    }
