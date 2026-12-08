"""Tests for the Nitendra <-> Marco & Gaurav integration interface contract."""

import pytest

from reliability.model_interface import (
    CANONICAL_FEATURES,
    INTERFACE_VERSION,
    validate_feature_order,
    validate_score_export,
    validate_window_input_record,
)


def _valid_window_record(expected=4):
    return {
        "window_id": "report_window:abc123",
        "expected_report_count": expected,
        "report_available": [True, False, True, None][:expected],
        "kpi_valid": {
            f: [True, False, True, None][:expected] for f in CANONICAL_FEATURES
        },
        "values": {
            f: [1.5, None, 2.5, None][:expected] for f in CANONICAL_FEATURES
        },
    }


def test_feature_order_rejects_metadata_and_permutation():
    assert validate_feature_order(CANONICAL_FEATURES) == CANONICAL_FEATURES
    assert validate_feature_order(("dlMcs", "sinr")) == ("dlMcs", "sinr")
    with pytest.raises(ValueError):
        validate_feature_order(("sinr", "dlMcs"))
    with pytest.raises(ValueError):
        validate_feature_order(("dlMcs", "timestamp"))
    with pytest.raises(ValueError):
        validate_feature_order(("dlMcs", "dlBytes"))
    with pytest.raises(ValueError):
        validate_feature_order(("dlMcs", "dlMcs"))


def test_window_input_record_tracks_availability_and_rejects_inconsistencies():
    rec = _valid_window_record(4)
    summary = validate_window_input_record(rec)
    assert summary["observed_report_count"] == 2
    assert summary["fully_valid_report_count"] == 2
    assert summary["unknown_report_mask_count"] == 1

    # Dropped report slot cannot mark a KPI valid
    bad_dropped = _valid_window_record(4)
    bad_dropped["kpi_valid"]["dlMcs"][1] = True
    bad_dropped["values"]["dlMcs"][1] = 3.0
    with pytest.raises(ValueError):
        validate_window_input_record(bad_dropped)

    # Collapsing missing slots changes sequence length -> rejected
    bad_len = _valid_window_record(4)
    bad_len["report_available"] = [True, True]
    with pytest.raises(ValueError):
        validate_window_input_record(bad_len)

    # Structurally unexposed vendor feature cannot be marked True
    bad_vendor = _valid_window_record(4)
    bad_vendor["vendor_exposed_features"] = ("dlMcs",)
    with pytest.raises(ValueError):
        validate_window_input_record(bad_vendor)


def test_score_export_validator_enforces_completeness_and_finite_scores():
    export = {
        "schema_version": INTERFACE_VERSION,
        "feature_names": list(CANONICAL_FEATURES),
        "score_type": "calibrated_probability",
        "score_direction": "higher_is_more_attack",
        "test_partition_untouched": True,
        "window_predictions": [
            {"window_id": "w1", "attack_score": 0.85, "missing_score_reason": None},
            {"window_id": "w2", "attack_score": None, "missing_score_reason": "NO_OBSERVATIONS"},
        ],
    }
    summary = validate_score_export(export, ["w1", "w2"])
    assert summary == {
        "planned_windows": 2,
        "scored_windows": 1,
        "unscored_windows": 1,
        "missing_reasons": {"NO_OBSERVATIONS": 1},
    }

    bad_missing = dict(export)
    bad_missing["window_predictions"] = [export["window_predictions"][0]]
    with pytest.raises(ValueError):
        validate_score_export(bad_missing, ["w1", "w2"])

    bad_test = dict(export, test_partition_untouched=False)
    with pytest.raises(ValueError):
        validate_score_export(bad_test, ["w1", "w2"])
