"""Synthetic tests for the observable-quality mask producer.

No dataset evidence is used: fixtures are tiny in-memory databases and
manifests with the documented schemas. These are software checks, not
empirical quality or policy results.
"""

from __future__ import annotations

import json
import sqlite3

import pytest

from reliability.mask_producer import (FEATURES, MAX_REPORTS, SCHEMA_VERSION,
                                       build_mask_record, fetch_feature_rows,
                                       load_window_grid, run_export,
                                       validate_exposure)


def _make_database(path, rows):
    columns = ",".join(f'"{feature}" REAL' for feature in FEATURES)
    with sqlite3.connect(path) as db:
        db.execute(f"CREATE TABLE lower_layer_data ({columns})")
        fields = ",".join(["rowid"] + [f'"{feature}"' for feature in FEATURES])
        marks = ",".join("?" for _ in range(len(FEATURES) + 1))
        for row in rows:
            db.execute(
                f"INSERT INTO lower_layer_data ({fields}) VALUES ({marks})",
                [row["rowid"]] + [row.get(feature) for feature in FEATURES])


def _row(rowid, **overrides):
    row = {"rowid": rowid, **{feature: float(rowid) for feature in FEATURES}}
    row.update(overrides)
    return row


def _window(window_id, rowids, category="Benign", partial=False):
    return {
        "window_id": window_id,
        "provisional_group_id": "source_group:test",
        "identity": {"cellid": 1, "rnti": "01", "ue_id": 1},
        "source_path": "Benign/test.txt",
        "attack_category": category,
        "is_partial": partial,
        "expected_report_count": len(rowids),
        "report_references": [{"database_rowid": rowid, "source_line": slot + 1}
                              for slot, rowid in enumerate(rowids)],
    }


def _write_manifests(tmp_path, windows, assignments=None):
    window_manifest = tmp_path / "window_manifest.json"
    window_manifest.write_text(json.dumps({
        "policy_id": "EP-4_test",
        "complete_windows": sum(1 for w in windows if not w["is_partial"]),
        "partial_windows": sum(1 for w in windows if w["is_partial"]),
        "windows": windows}), encoding="utf-8")
    if assignments is None:
        assignments = [
            {"window_id": w["window_id"],
             "partition": "train" if index == 0 else "validation",
             "is_partial": w["is_partial"],
             "training_cv_heldout_fold": 1}
            for index, w in enumerate(windows)]
    split_manifest = tmp_path / "split_manifest.json"
    split_manifest.write_text(json.dumps({
        "independence_status": "provisional source-file benchmark; capture independence unverified",
        "window_assignments": assignments}), encoding="utf-8")
    return window_manifest, split_manifest


def _records_from(tmp_path, rows, windows, exposed=FEATURES):
    _make_database(tmp_path / "Lower_Layer_Data.db", rows)
    window_manifest, split_manifest = _write_manifests(tmp_path, windows)
    _, grid = load_window_grid(window_manifest, split_manifest)
    fetched = fetch_feature_rows(tmp_path / "Lower_Layer_Data.db",
                                 [ref["database_rowid"]
                                  for w in windows
                                  for ref in w["report_references"]])
    return [build_mask_record(entry["window"], entry["partition"],
                              entry["training_cv_heldout_fold"], fetched, exposed)
            for entry in grid]


def test_clean_record_marks_every_slot_valid(tmp_path):
    rows = [_row(rowid) for rowid in range(1, 11)]
    windows = [_window("report_window:full", list(range(1, 11)))]
    record = _records_from(tmp_path, rows, windows)[0]
    assert record["expected_report_count"] == 10
    assert record["observed_report_count"] == 10
    assert record["report_available"] == [True] * 10
    for feature in FEATURES:
        assert record["kpi_valid"][feature] == [True] * 10
        assert record["values"][feature] == [float(rowid) for rowid in range(1, 11)]


def test_missing_value_is_known_invalid_not_unknown_and_report_still_available(tmp_path):
    rows = [_row(1), _row(2, dlMcs=None), _row(3)]
    windows = [_window("report_window:gap", [1, 2, 3], partial=True)]
    record = _records_from(tmp_path, rows, windows)[0]
    assert record["report_available"] == [True, True, True]
    assert record["observed_report_count"] == 3
    assert record["kpi_valid"]["dlMcs"] == [True, False, True]
    assert record["values"]["dlMcs"] == [1.0, None, 3.0]
    assert record["kpi_valid"]["rsrq"] == [True, True, True]


def test_tail_window_keeps_actual_expected_length(tmp_path):
    rows = [_row(rowid) for rowid in (5, 6, 7)]
    windows = [_window("report_window:tail", [5, 6, 7], partial=True)]
    record = _records_from(tmp_path, rows, windows)[0]
    assert record["is_partial"] is True
    assert record["expected_report_count"] == 3
    assert len(record["report_available"]) == 3
    assert all(len(record["kpi_valid"][f]) == 3 for f in FEATURES)


def test_exposure_profile_marks_unexposed_invalid_without_oracle_values(tmp_path):
    rows = [_row(1), _row(2)]
    windows = [_window("report_window:profile", [1, 2])]
    exposed = ("dlMcs", "rsrq")
    record = _records_from(tmp_path, rows, windows, exposed=exposed)[0]
    assert record["vendor_exposed_features"] == ["dlMcs", "rsrq"]
    assert record["kpi_valid"]["dlMcs"] == [True, True]
    assert record["kpi_valid"]["rsrq"] == [True, True]
    for feature in FEATURES:
        if feature not in exposed:
            assert record["kpi_valid"][feature] == [False, False]
            assert record["values"][feature] == [None, None]


def test_nonnumeric_value_is_known_invalid(tmp_path):
    rows = [_row(1, cqi="not-a-number")]
    windows = [_window("report_window:bad", [1], partial=True)]
    record = _records_from(tmp_path, rows, windows)[0]
    assert record["kpi_valid"]["cqi"] == [False]
    assert record["values"]["cqi"] == [None]


def test_missing_database_row_raises():
    import pathlib
    import tempfile
    tmp = pathlib.Path(tempfile.mkdtemp())
    _make_database(tmp / "Lower_Layer_Data.db", [_row(1)])
    with pytest.raises(ValueError, match="absent from snapshot"):
        fetch_feature_rows(tmp / "Lower_Layer_Data.db", [1, 999])


def test_expected_length_mismatch_raises():
    rows = {1: {feature: 1.0 for feature in FEATURES}}
    window = _window("report_window:bad", [1])
    window["expected_report_count"] = MAX_REPORTS
    with pytest.raises(ValueError, match="invalid expected window length"):
        build_mask_record(window, "train", 1, rows, FEATURES)


def test_split_assignment_must_cover_grid(tmp_path):
    _make_database(tmp_path / "Lower_Layer_Data.db", [_row(1)])
    window_manifest, _ = _write_manifests(tmp_path, [_window("report_window:a", [1])])
    split_manifest = tmp_path / "split_manifest.json"
    split_manifest.write_text(json.dumps({"window_assignments": []}), encoding="utf-8")
    with pytest.raises(ValueError, match="do not match"):
        load_window_grid(window_manifest, split_manifest)


def test_run_export_end_to_end_and_determinism(tmp_path):
    rows = [_row(rowid) for rowid in range(1, 14)]
    rows[6]["dlBler"] = None  # one known-missing value in the second window
    _make_database(tmp_path / "Lower_Layer_Data.db", rows)
    windows = [_window("report_window:b", list(range(1, 11))),
               _window("report_window:a", list(range(11, 14)), partial=True)]
    window_manifest, split_manifest = _write_manifests(tmp_path, windows)
    output = tmp_path / "masks.json"
    export = run_export(tmp_path, window_manifest, split_manifest, output)
    assert output.is_file()
    assert export["schema_version"] == SCHEMA_VERSION
    assert export["contract_status"].startswith("AP-2 PROPOSED")
    assert [r["window_id"] for r in export["windows"]] == ["report_window:a", "report_window:b"]
    summary = export["summary"]
    assert summary["grid"]["windows"] == 2
    assert summary["grid"]["partial_windows"] == 1
    assert summary["grid"]["planned_report_slots"] == 13
    assert summary["masks"]["report_available_false"] == 0
    assert summary["masks"]["kpi_valid_false"]["dlBler"] == 1
    assert summary["masks"]["windows_with_any_invalid"] == 1
    assert summary["masks"]["fully_valid_windows"] == 1
    # Determinism: records identical across runs (header timestamp excluded).
    second = tmp_path / "masks2.json"
    repeat = run_export(tmp_path, window_manifest, split_manifest, second)
    assert repeat["windows"] == export["windows"]
    assert repeat["summary"] == export["summary"]


def test_run_export_refuses_existing_output(tmp_path):
    _make_database(tmp_path / "Lower_Layer_Data.db", [_row(1)])
    windows = [_window("report_window:a", [1], partial=True)]
    window_manifest, split_manifest = _write_manifests(tmp_path, windows)
    output = tmp_path / "masks.json"
    run_export(tmp_path, window_manifest, split_manifest, output)
    with pytest.raises(FileExistsError):
        run_export(tmp_path, window_manifest, split_manifest, output)


def test_row_reused_across_windows_raises(tmp_path):
    _make_database(tmp_path / "Lower_Layer_Data.db", [_row(1)])
    windows = [_window("report_window:a", [1]),
               _window("report_window:b", [1])]
    window_manifest, split_manifest = _write_manifests(tmp_path, windows)
    with pytest.raises(ValueError, match="more than one window"):
        run_export(tmp_path, window_manifest, split_manifest, tmp_path / "masks.json")


def test_records_pass_nitendra_interface_validator(tmp_path):
    from reliability.model_interface import validate_window_input_record
    rows = [_row(1), _row(2, dlMcs=None), _row(3)]
    windows = [_window("report_window:validated", [1, 2, 3], partial=True)]
    record = _records_from(tmp_path, rows, windows)[0]
    result = validate_window_input_record(record)
    assert result["window_id"] == "report_window:validated"
    assert result["expected_report_count"] == 3
    assert result["observed_report_count"] == 3
    assert result["fully_valid_report_count"] == 2  # slot 2: dlMcs known-missing
    assert result["vendor_exposed_features"] == tuple(FEATURES)


def test_profiled_records_pass_interface_validator(tmp_path):
    from reliability.model_interface import validate_window_input_record
    rows = [_row(1), _row(2)]
    windows = [_window("report_window:profiled", [1, 2])]
    exposed = ("dlMcs", "rsrq")
    record = _records_from(tmp_path, rows, windows, exposed=exposed)[0]
    result = validate_window_input_record(record)
    assert result["vendor_exposed_features"] == ("dlMcs", "rsrq")
    assert result["observed_report_count"] == 2


def test_validate_exposure_rules():
    assert validate_exposure(["dlMcs", "rsrq"]) == ("dlMcs", "rsrq")
    assert validate_exposure(list(FEATURES)) == FEATURES
    with pytest.raises(ValueError, match="nonempty"):
        validate_exposure([])
    with pytest.raises(ValueError, match="outside the canonical"):
        validate_exposure(["dlMcs", "bogus"])
    with pytest.raises(ValueError, match="canonical feature order"):
        validate_exposure(["rsrq", "dlMcs"])
    with pytest.raises(ValueError, match="duplicate"):
        validate_exposure(["dlMcs", "dlMcs"])
