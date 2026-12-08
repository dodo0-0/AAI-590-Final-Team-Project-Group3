"""Observable-quality mask producer for the proposed AP-2 interface.

Materializes pre-imputation availability/validity mask records for every
planned window in the fixed EP-4 grid, reading the approved window and
split manifests plus the read-only SQLite snapshot. This is Marco's
producer-side workstream: a clean-grid baseline (every planned report
observed; every finite recorded value valid) with declared
vendor-exposure profiles in which structurally unexposed KPIs are marked
known-invalid rather than silently dropped.

Record semantics follow AP-1's tri-state masks (True = observed-valid,
False = known missing/invalid, None/absent = unknown) and the record
shape proposed for the Nitendra<->Marco interface
(docs/integration_interface_nitendra_marco.md, merged via PR #1). The
canonical feature order and window cap are imported from
model_interface.py so producer and consumer share one source of truth.
The producer contract remains UNAGREED (AP-2 pending team sign-off):
this module is a reviewable implementation of the proposed contract,
not a finalized API. Degradation/playback scenarios are deliberately
not implemented (parked as secondary per decision D022). No values are
imputed, no windows are dropped, and no report slots are shifted.
"""

from __future__ import annotations

import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3

try:
    from .data_audit import sha256
    from .timing_audit import finite_number
    from .model_interface import CANONICAL_FEATURES, MAX_WINDOW_REPORTS
except ImportError:  # script execution: python src/reliability/mask_producer.py
    from data_audit import sha256
    from timing_audit import finite_number
    from model_interface import CANONICAL_FEATURES, MAX_WINDOW_REPORTS

FEATURES = CANONICAL_FEATURES
MAX_REPORTS = MAX_WINDOW_REPORTS
SCHEMA_VERSION = "marco_mask_export_v1"
PARTITIONS = ("train", "validation", "test")
CONTRACT_STATUS = "AP-2 PROPOSED (interface draft v0.1); UNAGREED"
GRID_STATUS = "CLEAN GRID BASELINE; NO DEGRADATION SCENARIOS (parked per D022)"


def validate_exposure(requested: list[str]) -> tuple[str, ...]:
    """Validate a declared vendor-exposure subset in canonical feature order."""
    if not requested:
        raise ValueError("exposed feature list must be nonempty")
    if len(set(requested)) != len(requested):
        raise ValueError("duplicate feature names in exposure request")
    unknown = [name for name in requested if name not in FEATURES]
    if unknown:
        raise ValueError(f"features outside the canonical radio set: {unknown}")
    indices = [FEATURES.index(name) for name in requested]
    if indices != sorted(indices):
        raise ValueError("exposure request must preserve canonical feature order")
    return tuple(requested)


def load_window_grid(window_manifest_path: Path,
                     split_manifest_path: Path) -> tuple[dict, list[dict]]:
    """Load planned windows joined with their frozen partition assignment."""
    window_manifest = json.loads(window_manifest_path.read_text(encoding="utf-8"))
    split_manifest = json.loads(split_manifest_path.read_text(encoding="utf-8"))
    windows = window_manifest["windows"]
    declared = window_manifest.get("complete_windows"), window_manifest.get("partial_windows")
    if all(isinstance(count, int) for count in declared):
        if declared[0] + declared[1] != len(windows):
            raise ValueError("window count disagrees with manifest header")
    assignments = split_manifest["window_assignments"]
    assigned = {item["window_id"]: item for item in assignments}
    if len(assigned) != len(assignments):
        raise ValueError("duplicate window_id in split assignments")
    if set(assigned) != {window["window_id"] for window in windows}:
        raise ValueError("split assignments do not match the window manifest grid")
    grid = []
    for window in windows:
        item = assigned[window["window_id"]]
        partition = item["partition"]
        if partition not in PARTITIONS:
            raise ValueError(f"unknown partition: {partition}")
        if window["is_partial"] is not item["is_partial"]:
            raise ValueError("tail flag disagreement between manifests")
        grid.append({"window": window, "partition": partition,
                     "training_cv_heldout_fold": item.get("training_cv_heldout_fold")})
    return window_manifest, grid


def fetch_feature_rows(db_path: Path, rowids: list[int]) -> dict[int, dict]:
    """Read the canonical feature values of the referenced rows, read-only."""
    rows: dict[int, dict] = {}
    with closing(sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro",
                                 uri=True)) as db:
        db.row_factory = sqlite3.Row
        columns = ",".join('"' + feature + '"' for feature in FEATURES)
        for start in range(0, len(rowids), 500):
            chunk = rowids[start:start + 500]
            query = ("SELECT rowid AS database_rowid," + columns +
                     " FROM lower_layer_data WHERE rowid IN (" +
                     ",".join("?" for _ in chunk) + ")")
            for row in db.execute(query, chunk):
                rows[row["database_rowid"]] = {feature: row[feature]
                                               for feature in FEATURES}
    missing = sorted(set(rowids) - set(rows))
    if missing:
        raise ValueError(f"referenced database rows absent from snapshot: {missing[:5]}")
    return rows


def build_mask_record(window: dict, partition: str,
                      training_cv_heldout_fold, rows: dict[int, dict],
                      exposed_features: tuple[str, ...]) -> dict:
    """Build one pre-imputation mask record; no imputation, no slot shifting."""
    expected = window["expected_report_count"]
    references = window["report_references"]
    if not 1 <= expected <= MAX_REPORTS or len(references) != expected:
        raise ValueError(f"invalid expected window length: {window['window_id']}")
    report_available: list[bool] = []
    kpi_valid: dict[str, list] = {feature: [] for feature in FEATURES}
    values: dict[str, list] = {feature: [] for feature in FEATURES}
    for reference in references:
        row = rows[reference["database_rowid"]]
        report_available.append(True)
        for feature in FEATURES:
            raw = row[feature]
            if feature not in exposed_features:
                # Structurally unexposed KPI: known-invalid, no oracle value supplied.
                kpi_valid[feature].append(False)
                values[feature].append(None)
            elif finite_number(raw):
                kpi_valid[feature].append(True)
                values[feature].append(raw)
            else:
                # Recorded row with absent or non-finite value: known missing/invalid.
                kpi_valid[feature].append(False)
                values[feature].append(None)
    return {
        "window_id": window["window_id"],
        "provisional_group_id": window["provisional_group_id"],
        "partition": partition,
        "training_cv_heldout_fold": training_cv_heldout_fold,
        "identity": window["identity"],
        "source_path": window["source_path"],
        "attack_category": window["attack_category"],
        "is_partial": window["is_partial"],
        "expected_report_count": expected,
        "observed_report_count": sum(1 for flag in report_available if flag is True),
        "vendor_exposed_features": [f for f in FEATURES if f in exposed_features],
        "report_available": report_available,
        "kpi_valid": kpi_valid,
        "values": values,
    }


def summarize_records(records: list[dict],
                      exposed_features: tuple[str, ...]) -> dict:
    """Count mask outcomes without dropping any planned window."""
    by_partition = {partition: 0 for partition in PARTITIONS}
    full_windows = partial_windows = 0
    fully_valid_windows = windows_with_any_invalid = all_missing_windows = 0
    planned_slots = observed_slots = 0
    valid_true = {feature: 0 for feature in FEATURES}
    valid_false = {feature: 0 for feature in FEATURES}
    valid_unknown = {feature: 0 for feature in FEATURES}
    for record in records:
        by_partition[record["partition"]] += 1
        if record["is_partial"]:
            partial_windows += 1
        else:
            full_windows += 1
        expected = record["expected_report_count"]
        planned_slots += expected
        observed_slots += record["observed_report_count"]
        if record["observed_report_count"] == 0:
            all_missing_windows += 1
        window_fully_valid = record["observed_report_count"] == expected
        for flag in record["report_available"]:
            if flag is None:
                window_fully_valid = False
        for feature in FEATURES:
            for slot in range(expected):
                flag = record["kpi_valid"][feature][slot]
                if flag is True:
                    valid_true[feature] += 1
                elif flag is False:
                    valid_false[feature] += 1
                    if feature in exposed_features:
                        window_fully_valid = False
                else:
                    valid_unknown[feature] += 1
                    window_fully_valid = False
        if window_fully_valid:
            fully_valid_windows += 1
        else:
            windows_with_any_invalid += 1
    return {
        "grid": {"windows": len(records), "full_windows": full_windows,
                 "partial_windows": partial_windows,
                 "planned_report_slots": planned_slots,
                 "observed_report_slots": observed_slots,
                 "by_partition": by_partition},
        "masks": {"report_available_true": observed_slots,
                  "report_available_false": planned_slots - observed_slots,
                  "report_available_unknown": sum(
                      1 for record in records
                      for flag in record["report_available"] if flag is None),
                  "kpi_valid_true": valid_true,
                  "kpi_valid_false": valid_false,
                  "kpi_valid_unknown": valid_unknown,
                  "fully_valid_windows": fully_valid_windows,
                  "windows_with_any_invalid": windows_with_any_invalid,
                  "all_missing_windows": all_missing_windows},
        "exposure": {"exposed": list(exposed_features),
                     "unexposed": [f for f in FEATURES if f not in exposed_features]},
    }


def run_export(root: Path, window_manifest_path: Path, split_manifest_path: Path,
               output_path: Path, exposed_features: tuple[str, ...] = FEATURES,
               note: str | None = None) -> dict:
    """Build and write the mask export; refuse overwrites, verify input hashes."""
    if output_path.exists():
        raise FileExistsError(f"output already exists: {output_path}")
    db_path = root / "Lower_Layer_Data.db"
    if not db_path.is_file():
        raise FileNotFoundError(f"database not found: {db_path}")
    inputs = {"window_manifest": window_manifest_path, "split_manifest": split_manifest_path,
              "database": db_path}
    hashes_before = {name: sha256(path) for name, path in inputs.items()}
    window_manifest, grid = load_window_grid(window_manifest_path, split_manifest_path)
    rowids = [reference["database_rowid"]
              for entry in grid
              for reference in entry["window"]["report_references"]]
    if len(rowids) != len(set(rowids)):
        raise ValueError("a database row is referenced by more than one window")
    rows = fetch_feature_rows(db_path, rowids)
    records = [build_mask_record(entry["window"], entry["partition"],
                                 entry["training_cv_heldout_fold"], rows,
                                 exposed_features)
               for entry in grid]
    records.sort(key=lambda record: record["window_id"])
    hashes_after = {name: sha256(path) for name, path in inputs.items()}
    if hashes_after != hashes_before:
        raise RuntimeError("input files changed while building the export")
    export = {
        "schema_version": SCHEMA_VERSION,
        "producer": "src/reliability/mask_producer.py",
        "producer_source_sha256": sha256(Path(__file__).resolve()),
        "produced_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "grid_status": GRID_STATUS,
        "contract_status": CONTRACT_STATUS,
        "note": note,
        "features": list(FEATURES),
        "vendor_exposed_features": [f for f in FEATURES if f in exposed_features],
        "inputs": {name: {"path": str(path), "sha256": digest}
                   for name, (path, digest) in {
                       name: (inputs[name], hashes_before[name]) for name in inputs}.items()},
        "input_hashes_unchanged": True,
        "window_policy_id": window_manifest.get("policy_id"),
        "independence_status": json.loads(
            split_manifest_path.read_text(encoding="utf-8")).get("independence_status"),
        "summary": summarize_records(records, exposed_features),
        "windows": records,
    }
    output_path.write_text(json.dumps(export), encoding="utf-8")
    return export


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build pre-imputation observable-quality mask records "
                    "for the fixed EP-4 window grid (clean-grid baseline).")
    parser.add_argument("--root", type=Path, required=True,
                        help="data root containing Lower_Layer_Data.db")
    parser.add_argument("--window-manifest", type=Path, required=True)
    parser.add_argument("--split-manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expose", default=None,
                        help="comma-separated canonical feature subset "
                             "(default: all 13 features)")
    parser.add_argument("--note", default=None, help="provenance note recorded verbatim")
    args = parser.parse_args()
    exposed = (validate_exposure([name.strip() for name in args.expose.split(",")])
               if args.expose else FEATURES)
    export = run_export(args.root, args.window_manifest, args.split_manifest,
                        args.output, exposed, args.note)
    print(json.dumps(export["summary"], indent=2))
    print(f"output: {args.output}")
    print(f"output sha256: {sha256(args.output)}")


if __name__ == "__main__":
    main()
