"""Tests for modular GRU training, train-only scaling, and validation tracking."""

import pytest

torch = pytest.importorskip("torch")

from reliability.gru_pipeline import (
    GRUBinaryClassifier,
    build_model,
    compute_file_proxy_summary,
    encode_windows_with_scaler,
    fit_standardizer,
    parameter_hash,
    train_and_track_epochs,
    validate_and_collect_windows,
)
from reliability.model_interface import CANONICAL_FEATURES


def _synthetic_fixture():
    # 4 windows: 2 train (benign + attack), 2 validation (benign + attack with tail)
    rows = {}
    refs = {}
    windows = []
    specs = [
        ("w_tr_b", "train", "g_tr_b", "Benign", 0, [1, 2, 3], 1.0),
        ("w_tr_a", "train", "g_tr_a", "DoS", 1, [4, 5], 10.0),
        ("w_va_b", "validation", "g_va_b", "Benign", 0, [6, 7], 1.5),
        ("w_va_a", "validation", "g_va_a", "DDoS", 1, [8], 12.0),
    ]
    for wid, part, gid, cat, tt, rowids, base_val in specs:
        for rid in rowids:
            rows[rid] = {
                **{f: base_val + 0.1 * rid for f in CANONICAL_FEATURES},
                "timestamp": rid * 1000,
                "ue_id": 1,
                "rnti": "r1",
                "cellid": 1,
                "attack_category": cat,
                "traffic_type": tt,
            }
            refs[rid] = {
                "cohort": "primary_temporal",
                "source_path": gid + ".txt",
                "provisional_group_id": gid,
                "source_line": rid,
            }
        windows.append({
            "window_id": wid,
            "partition": part,
            "source_path": gid + ".txt",
            "provisional_group_id": gid,
            "attack_category": cat,
            "traffic_type": tt,
            "expected_report_count": len(rowids),
            "is_partial": len(rowids) < 10,
            "report_references": [{"database_rowid": rid, "source_line": rid} for rid in rowids],
            "identity": {"ue_id": 1, "rnti": "r1", "cellid": 1},
            "raw_timestamp_first": rowids[0] * 1000,
            "raw_timestamp_last": rowids[-1] * 1000,
        })
    return rows, refs, windows


def test_train_only_scaler_ignores_validation_rows_and_tracks_epochs():
    rows, refs, windows = _synthetic_fixture()
    # Add an extreme value in validation; it must NOT shift training scaler mean/std
    rows[8][CANONICAL_FEATURES[0]] = 5000.0

    tr_ws = [w for w in windows if w["partition"] == "train"]
    va_ws = [w for w in windows if w["partition"] == "validation"]

    tr_seqs, tr_y, tr_ids, _ = validate_and_collect_windows(rows, tr_ws, refs)
    va_seqs, va_y, _, va_meta = validate_and_collect_windows(rows, va_ws, refs)

    scaler = fit_standardizer(rows, tr_ids, CANONICAL_FEATURES, fit_scope="train_only")
    assert scaler["fit_report_count"] == 5
    assert scaler["mean"][0] < 10.0

    x_tr, len_tr, y_tr = encode_windows_with_scaler(rows, tr_seqs, tr_y, scaler)
    x_va, len_va, y_va = encode_windows_with_scaler(rows, va_seqs, va_y, scaler)
    assert x_tr.shape == (2, 10, 13) and x_va.shape == (2, 10, 13)
    assert x_va[1, 1:].count_nonzero() == 0

    trained = train_and_track_epochs(
        x_tr, len_tr, y_tr, x_va, len_va, y_va,
        epochs=4, batch_size=2, seed=42, lr=0.05,
    )
    assert len(trained["history"]) == 4
    assert all("training_loss" in h and "validation_loss" in h for h in trained["history"])
    assert trained["initial_parameter_sha256"] != trained["final_parameter_sha256"]
    assert 1 <= trained["best_epoch"] <= 4

    reloaded = GRUBinaryClassifier()
    reloaded.load_state_dict(trained["best_model_state"])
    assert parameter_hash(reloaded) != trained["initial_parameter_sha256"]


def test_file_proxy_summary_aggregates_by_max():
    summary = compute_file_proxy_summary([
        {"provisional_group_id": "g_b", "label": 0, "attack_category": "Benign", "attack_score": 0.1},
        {"provisional_group_id": "g_b", "label": 0, "attack_category": "Benign", "attack_score": 0.3},
        {"provisional_group_id": "g_a", "label": 1, "attack_category": "DoS", "attack_score": 0.2},
        {"provisional_group_id": "g_a", "label": 1, "attack_category": "DoS", "attack_score": 0.9},
    ])
    scores = {g["provisional_group_id"]: g["file_proxy_score"] for g in summary["groups"]}
    assert scores == {"g_b": 0.3, "g_a": 0.9}
    assert summary["file_proxy_roc_auc"]["value"] == 1.0
    assert summary["file_proxy_ap"]["value"] == 1.0


@pytest.mark.parametrize("model_type", ["gru", "tcn", "row_linear"])
def test_all_model_types_are_padding_invariant_and_train_with_target_epoch(model_type):
    torch.manual_seed(42)
    model = build_model(model_type, hidden_size=16, layers=2, dropout=0.1)
    model.eval()
    x = torch.randn(2, 10, 13)
    lengths = torch.tensor([3, 1])
    expected = model(x, lengths)
    corrupted = x.clone()
    corrupted[0, 3:] = 99999.0
    corrupted[1, 1:] = -99999.0
    assert torch.allclose(expected, model(corrupted, lengths), atol=1e-6)

    rows, refs, windows = _synthetic_fixture()
    tr_ws = [w for w in windows if w["partition"] == "train"]
    va_ws = [w for w in windows if w["partition"] == "validation"]
    tr_seqs, tr_y, tr_ids, _ = validate_and_collect_windows(rows, tr_ws, refs)
    va_seqs, va_y, _, _ = validate_and_collect_windows(rows, va_ws, refs)
    scaler = fit_standardizer(rows, tr_ids)
    x_tr, len_tr, y_tr = encode_windows_with_scaler(rows, tr_seqs, tr_y, scaler)
    x_va, len_va, y_va = encode_windows_with_scaler(rows, va_seqs, va_y, scaler)

    res = train_and_track_epochs(
        x_tr, len_tr, y_tr, x_va, len_va, y_va,
        model_type=model_type, hidden_size=16, layers=2, dropout=0.1,
        epochs=3, batch_size=2, pos_weight_mode="balanced", target_epoch=2,
    )
    assert res["effective_pos_weight"] == 1.0
    assert res["target_epoch"] == 2
    assert res["target_model_state"] is not None
