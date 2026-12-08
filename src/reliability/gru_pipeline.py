"""Modular GRU training, grouped CV, calibration, and validation evaluation pipeline.

Starts from initial-smoke-5-1/assignment51_gru.py and extends it for Nitendra's
capstone deliverables:
- Training-only standardization fitted strictly per fit split (CV fold or outer train)
- Multi-epoch training with per-epoch train & validation loss logging and checkpoints
- 3-fold grouped CV inside training + OOF temperature-scaling calibration
- Validation window & file_proxy_* scoring and learning-behavior diagnostics
- Held-out test partition strictly untouched (never queried from SQLite)
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import closing
import copy
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import platform
import random
import sqlite3
import sys
import time

import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

try:
    from .calibration import (
        apply_temperature,
        average_precision_binary,
        binary_nll_from_logits,
        fit_temperature,
        roc_auc_binary,
        select_validation_threshold,
        sigmoid,
        summarize_binary_metrics,
    )
    from .data_audit import sha256
    from .model_interface import (
        CANONICAL_FEATURES,
        INTERFACE_VERSION,
        MAX_WINDOW_REPORTS,
        validate_feature_order,
        validate_score_export,
    )
    from .models import (
        GRUBinaryClassifier,
        RowMeanLinearClassifier,
        TCNBinaryClassifier,
        build_model,
    )
    from .split_manifest import build_splits
except ImportError:
    from calibration import (
        apply_temperature,
        average_precision_binary,
        binary_nll_from_logits,
        fit_temperature,
        roc_auc_binary,
        select_validation_threshold,
        sigmoid,
        summarize_binary_metrics,
    )
    from data_audit import sha256
    from model_interface import (
        CANONICAL_FEATURES,
        INTERFACE_VERSION,
        MAX_WINDOW_REPORTS,
        validate_feature_order,
        validate_score_export,
    )
    from models import (
        GRUBinaryClassifier,
        RowMeanLinearClassifier,
        TCNBinaryClassifier,
        build_model,
    )
    from split_manifest import build_splits


PARENT_MANIFESTS = (
    "cohort_group_manifest_ep1_ep2_2026-11-15.json",
    "window_manifest_ep1_ep4_2026-11-15.json",
    "split_manifest_ep1_ep5_2026-11-15.json",
)
DEV_PARTITIONS = frozenset({"train", "validation"})


def validate_and_collect_windows(
    rows: dict[int, dict],
    windows: list[dict],
    refs: dict[int, dict],
    features: tuple[str, ...] = CANONICAL_FEATURES,
    max_reports: int = MAX_WINDOW_REPORTS,
) -> tuple[list[list[int]], list[int], list[int], list[dict]]:
    """Verify cohort/group/order/clock/label/finite invariants for a set of windows."""
    validate_feature_order(features)
    seen_rows: set[int] = set()
    seen_windows: set[str] = set()
    ordered_ids: list[int] = []
    sequences: list[list[int]] = []
    labels: list[int] = []
    metadata: list[dict] = []

    for window in windows:
        wid = window["window_id"]
        if wid in seen_windows:
            raise ValueError(f"Duplicate window: {wid}")
        seen_windows.add(wid)
        reports = window["report_references"]
        if not (1 <= len(reports) <= max_reports) or len(reports) != window["expected_report_count"]:
            raise ValueError(f"Invalid expected window length for {wid}")
        truth = 0 if window["attack_category"] == "Benign" else 1
        if window["traffic_type"] != truth:
            raise ValueError(f"Window binary label mismatch for {wid}")

        ids: list[int] = []
        lines: list[int] = []
        clocks: list[float] = []
        for reference in reports:
            rowid = reference["database_rowid"]
            if rowid in seen_rows:
                raise ValueError(f"Report {rowid} duplicated across windows")
            row, ref = rows[rowid], refs[rowid]
            if (
                ref["cohort"] != "primary_temporal"
                or ref["source_path"] != window["source_path"]
                or ref["provisional_group_id"] != window["provisional_group_id"]
                or ref["source_line"] != reference["source_line"]
            ):
                raise ValueError(f"Source/cohort/group boundary mismatch in {wid}")
            if row["attack_category"] != window["attack_category"] or row["traffic_type"] != truth:
                raise ValueError(f"Mixed or contradictory labels in {wid}")
            if any(row[field] != value for field, value in window["identity"].items()):
                raise ValueError(f"UE/cell/RNTI boundary mismatch in {wid}")
            clock = row["timestamp"]
            if type(clock) not in (int, float) or not math.isfinite(clock):
                raise ValueError(f"Unsupported clock in {wid}")
            if any(type(row[f]) not in (int, float) or not math.isfinite(row[f]) for f in features):
                raise ValueError(f"Missing/nonfinite feature in {wid}; no implicit imputation")
            seen_rows.add(rowid)
            ordered_ids.append(rowid)
            ids.append(rowid)
            lines.append(reference["source_line"])
            clocks.append(clock)

        if any(a >= b for a, b in zip(lines, lines[1:])) or any(a >= b for a, b in zip(clocks, clocks[1:])):
            raise ValueError(f"Non-increasing source order or raw clocks in {wid}")
        if clocks[0] != window["raw_timestamp_first"] or clocks[-1] != window["raw_timestamp_last"]:
            raise ValueError(f"Window clock endpoints disagree in {wid}")

        sequences.append(ids)
        labels.append(truth)
        metadata.append({
            "window_id": wid,
            "provisional_group_id": window["provisional_group_id"],
            "attack_category": window["attack_category"],
            "expected_report_count": window["expected_report_count"],
            "is_partial": bool(window["is_partial"]),
            "label": truth,
        })

    if not ordered_ids:
        raise ValueError("No windows found in partition")
    return sequences, labels, ordered_ids, metadata


def fit_standardizer(
    rows: dict[int, dict],
    ordered_ids: list[int],
    features: tuple[str, ...] = CANONICAL_FEATURES,
    fit_scope: str = "train",
) -> dict:
    """Fit float64 mean and population SD strictly on fit-split referenced reports."""
    validate_feature_order(features)
    if not ordered_ids:
        raise ValueError("Cannot fit standardizer on zero reports")
    values = torch.tensor([[rows[i][f] for f in features] for i in ordered_ids], dtype=torch.float64)
    mean = values.mean(dim=0)
    std = values.std(dim=0, correction=0)
    constant = std == 0
    scale = torch.where(constant, torch.ones_like(std), std)
    return {
        "features": list(features),
        "mean": mean.tolist(),
        "scale_population_std": scale.tolist(),
        "constant_training_features": [f for f, c in zip(features, constant.tolist()) if c],
        "fit_report_count": len(ordered_ids),
        "fit_partition": fit_scope,
    }


def encode_windows_with_scaler(
    rows: dict[int, dict],
    sequences: list[list[int]],
    labels: list[int],
    scaler: dict,
    max_reports: int = MAX_WINDOW_REPORTS,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Standardize sequences using a pre-fitted training scaler and zero-pad tails."""
    features = tuple(scaler["features"])
    mean = torch.tensor(scaler["mean"], dtype=torch.float64)
    scale = torch.tensor(scaler["scale_population_std"], dtype=torch.float64)

    unique_ids = [rid for seq in sequences for rid in seq]
    raw = torch.tensor([[rows[i][f] for f in features] for i in unique_ids], dtype=torch.float64)
    transformed = ((raw - mean) / scale).float()
    by_id = {rid: transformed[idx] for idx, rid in enumerate(unique_ids)}

    x = torch.zeros(len(sequences), max_reports, len(features), dtype=torch.float32)
    lengths = torch.tensor([len(s) for s in sequences], dtype=torch.int64)
    for idx, seq in enumerate(sequences):
        x[idx, : len(seq)] = torch.stack([by_id[rid] for rid in seq])
    y = torch.tensor(labels, dtype=torch.float32)
    return x, lengths, y


def load_dev_data(
    project: Path,
    features: tuple[str, ...] = CANONICAL_FEATURES,
) -> dict:
    """Load ONLY primary train & validation windows/rows; keep held-out test untouched."""
    validate_feature_order(features)
    root = project / "data/radio"
    cp, wp, sp = [project / "results" / name for name in PARENT_MANIFESTS]
    hashes = {p.name: sha256(p) for p in (cp, wp, sp)}

    expected_splits = build_splits(root, cp, wp)
    splits = json.loads(sp.read_text(encoding="utf-8"))
    if splits != expected_splits:
        raise ValueError("Saved split differs from validated fixed policy")

    groups = [set(splits["partitions"][name]["group_ids"]) for name in ("train", "validation", "test")]
    if groups[0] & groups[1] or groups[0] & groups[2] or groups[1] & groups[2]:
        raise ValueError("Outer group leakage detected")

    cohort = json.loads(cp.read_text(encoding="utf-8"))
    window_manifest = json.loads(wp.read_text(encoding="utf-8"))
    assignment = {w["window_id"]: w for w in splits["window_assignments"]}
    refs = {r["database_rowid"]: r for r in cohort["rows"]}

    dev_windows = {}
    all_dev_ids = []
    for part in ("train", "validation"):
        ws = sorted(
            (w for w in window_manifest["windows"] if assignment[w["window_id"]]["partition"] == part),
            key=lambda w: w["window_id"],
        )
        dev_windows[part] = ws
        all_dev_ids.extend(r["database_rowid"] for w in ws for r in w["report_references"])

    if len(set(all_dev_ids)) != len(all_dev_ids):
        raise ValueError("Duplicate report references across dev splits")

    rows: dict[int, dict] = {}
    fields = [*features, "timestamp", "cellid", "ue_id", "rnti", "traffic_type", "attack_category"]
    db_uri = (root / "Lower_Layer_Data.db").resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(db_uri, uri=True)) as db:
        db.row_factory = sqlite3.Row
        sorted_ids = sorted(all_dev_ids)
        for start in range(0, len(sorted_ids), 900):
            chunk = sorted_ids[start : start + 900]
            query = (
                "SELECT rowid AS database_rowid,"
                + ",".join(f'"{f}"' for f in fields)
                + " FROM lower_layer_data WHERE rowid IN ("
                + ",".join("?" for _ in chunk)
                + ")"
            )
            rows.update((r["database_rowid"], dict(r)) for r in db.execute(query, chunk))
    if set(rows) != set(all_dev_ids):
        raise ValueError("Development rows missing from SQLite database")

    if any(sha256(project / "results" / name) != digest for name, digest in hashes.items()):
        raise ValueError("Parent manifest changed during data loading")

    return {
        "rows": rows,
        "refs": refs,
        "splits": splits,
        "assignment": assignment,
        "windows_by_partition": dev_windows,
        "parent_sha256": hashes,
        "source_snapshot": cohort["input_files"],
        "test_partition_untouched": True,
    }


def parameter_hash(model: nn.Module) -> str:
    """Deterministic SHA-256 of all tensor weights in state_dict."""
    digest = hashlib.sha256()
    for name, param in model.state_dict().items():
        digest.update(name.encode("utf-8"))
        digest.update(bytes(param.detach().cpu().contiguous().view(torch.uint8).flatten().tolist()))
    return digest.hexdigest()


def _clone_state_dict(model: nn.Module) -> dict[str, torch.Tensor]:
    return {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}


@torch.no_grad()
def predict_logits(model: nn.Module, x: torch.Tensor, lengths: torch.Tensor, batch_size: int = 256) -> list[float]:
    """Run deterministic inference without gradient tracking."""
    model.eval()
    logits: list[float] = []
    for start in range(0, len(x), batch_size):
        out = model(x[start : start + batch_size], lengths[start : start + batch_size])
        logits.extend(float(v) for v in out.detach().cpu().tolist())
    return logits


def _resolve_pos_weight(y_train: torch.Tensor, pos_weight: float | None, pos_weight_mode: str) -> float | None:
    if pos_weight is not None:
        return pos_weight
    if pos_weight_mode == "balanced":
        n_pos = int((y_train == 1).sum().item())
        n_neg = int((y_train == 0).sum().item())
        if n_pos == 0 or n_neg == 0:
            raise ValueError("Balanced pos_weight requires both classes in fit split")
        return n_neg / n_pos
    if pos_weight_mode != "none":
        raise ValueError(f"Unsupported pos_weight_mode: {pos_weight_mode}")
    return None


def train_and_track_epochs(
    x_train: torch.Tensor,
    len_train: torch.Tensor,
    y_train: torch.Tensor,
    x_val: torch.Tensor,
    len_val: torch.Tensor,
    y_val: torch.Tensor,
    *,
    model_type: str = "gru",
    input_size: int = len(CANONICAL_FEATURES),
    hidden_size: int = 32,
    layers: int = 1,
    dropout: float = 0.0,
    lr: float = 1e-3,
    weight_decay: float = 0.0,
    batch_size: int = 64,
    epochs: int = 25,
    seed: int = 42,
    pos_weight: float | None = None,
    pos_weight_mode: str = "none",
    target_epoch: int | None = None,
) -> dict:
    """Train a supported model while recording train and validation metrics each epoch."""
    if epochs < 1:
        raise ValueError("epochs must be >= 1")
    if target_epoch is not None and not (1 <= target_epoch <= epochs):
        raise ValueError("target_epoch must lie in 1..epochs")
    if set(int(v) for v in y_train.tolist()) != {0, 1}:
        raise ValueError("Training split must contain both binary classes")

    random.seed(seed)
    torch.manual_seed(seed)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)

    model = build_model(model_type, input_size=input_size, hidden_size=hidden_size, layers=layers, dropout=dropout)
    initial_hash = parameter_hash(model)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr, weight_decay=weight_decay)
    effective_pw = _resolve_pos_weight(y_train, pos_weight, pos_weight_mode)
    pw_tensor = torch.tensor([effective_pw], dtype=torch.float32) if effective_pw is not None else None
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=pw_tensor)
    loader = DataLoader(
        TensorDataset(x_train, len_train, y_train),
        batch_size=batch_size,
        shuffle=True,
        generator=torch.Generator().manual_seed(seed),
        num_workers=0,
        drop_last=False,
    )

    val_labels_int = [int(v) for v in y_val.tolist()]
    history: list[dict] = []
    best_val_loss = float("inf")
    best_epoch = 1
    best_model_state = None
    best_optimizer_state = None
    target_model_state = None
    target_optimizer_state = None

    for epoch in range(1, epochs + 1):
        t0 = time.perf_counter()
        model.train()
        total_train_loss = 0.0
        steps = 0
        for features, lens, truth in loader:
            optimizer.zero_grad(set_to_none=True)
            logits = model(features, lens)
            loss = loss_fn(logits, truth)
            if not torch.isfinite(loss):
                raise ValueError(f"Non-finite training loss at epoch {epoch}")
            loss.backward()
            if any(p.grad is not None and not torch.isfinite(p.grad).all() for p in model.parameters()):
                raise ValueError(f"Non-finite gradients at epoch {epoch}")
            optimizer.step()
            total_train_loss += float(loss.item()) * len(truth)
            steps += 1

        train_loss_epoch = total_train_loss / len(y_train)
        val_logits = predict_logits(model, x_val, len_val)
        val_loss_unweighted = binary_nll_from_logits(val_logits, val_labels_int)
        val_probs = [sigmoid(z) for z in val_logits]
        val_auc = roc_auc_binary(val_probs, val_labels_int)["value"]
        val_ap = average_precision_binary(val_probs, val_labels_int)["value"]
        elapsed = time.perf_counter() - t0

        record = {
            "epoch": epoch,
            "training_loss": train_loss_epoch,
            "validation_loss": val_loss_unweighted,
            "validation_roc_auc": val_auc,
            "validation_ap": val_ap,
            "optimizer_steps": steps,
            "train_windows": len(y_train),
            "validation_windows": len(y_val),
            "seconds": elapsed,
        }
        history.append(record)

        if val_loss_unweighted < best_val_loss:
            best_val_loss = val_loss_unweighted
            best_epoch = epoch
            best_model_state = _clone_state_dict(model)
            best_optimizer_state = copy.deepcopy(optimizer.state_dict())
        if target_epoch is not None and epoch == target_epoch:
            target_model_state = _clone_state_dict(model)
            target_optimizer_state = copy.deepcopy(optimizer.state_dict())

    final_hash = parameter_hash(model)
    if initial_hash == final_hash:
        raise ValueError("Model parameters did not update during training")

    return {
        "model": model,
        "optimizer": optimizer,
        "effective_pos_weight": effective_pw,
        "history": history,
        "initial_parameter_sha256": initial_hash,
        "final_parameter_sha256": final_hash,
        "final_model_state": _clone_state_dict(model),
        "best_epoch": best_epoch,
        "best_validation_loss": best_val_loss,
        "best_model_state": best_model_state,
        "best_optimizer_state": best_optimizer_state,
        "target_epoch": target_epoch,
        "target_model_state": target_model_state,
        "target_optimizer_state": target_optimizer_state,
    }


def compute_file_proxy_summary(window_records: list[dict], threshold: float | None = None) -> dict:
    """Aggregate window scores per provisional source-file group via EP-6 max rule."""
    by_group: dict[str, list[dict]] = defaultdict(list)
    for rec in window_records:
        by_group[rec["provisional_group_id"]].append(rec)

    group_rows = []
    scores = []
    labels = []
    for gid in sorted(by_group):
        children = by_group[gid]
        child_labels = {c["label"] for c in children}
        if len(child_labels) != 1:
            raise ValueError(f"Mixed truth labels inside provisional group {gid}")
        truth = next(iter(child_labels))
        finite_scores = [c["attack_score"] for c in children if c["attack_score"] is not None]
        file_score = max(finite_scores) if finite_scores else None
        group_rows.append({
            "provisional_group_id": gid,
            "label": truth,
            "attack_category": children[0]["attack_category"],
            "planned_window_count": len(children),
            "scored_window_count": len(finite_scores),
            "scored_window_fraction": len(finite_scores) / len(children),
            "file_proxy_score": file_score,
        })
        if file_score is not None:
            scores.append(file_score)
            labels.append(truth)

    roc_auc = roc_auc_binary(scores, labels) if scores else {"value": None, "na_reason": "NO_SCORES"}
    ap = average_precision_binary(scores, labels) if scores else {"value": None, "na_reason": "NO_SCORES"}
    selected_thresh = select_validation_threshold(scores, labels) if scores else {"threshold": None, "utility": None}

    eval_thresh = threshold if threshold is not None else selected_thresh.get("threshold")
    thresholded = None
    if eval_thresh is not None and scores:
        tp = sum(1 for s, y in zip(scores, labels) if s >= eval_thresh and y == 1)
        fp = sum(1 for s, y in zip(scores, labels) if s >= eval_thresh and y == 0)
        n_pos = sum(labels)
        n_neg = len(labels) - n_pos
        tn = n_neg - fp
        fn = n_pos - tp
        thresholded = {
            "threshold": eval_thresh,
            "counts": {"TP": tp, "FP": fp, "TN": tn, "FN": fn},
            "equal_class_utility": 0.5 * (tp / n_pos + tn / n_neg) if n_pos and n_neg else None,
        }

    return {
        "unit_label": "file_proxy (capture independence unverified)",
        "group_count": len(group_rows),
        "support": {"attack_groups": sum(labels), "benign_groups": len(labels) - sum(labels)},
        "file_proxy_ap": ap,
        "file_proxy_roc_auc": roc_auc,
        "validation_utility_threshold_selection": selected_thresh,
        "thresholded_summary": thresholded,
        "groups": group_rows,
    }


def _evaluate_window_predictions(
    metadata: list[dict],
    logits: list[float],
    temperature: float,
) -> tuple[list[dict], dict]:
    """Assemble per-window scores and compute uncalibrated vs calibrated metrics."""
    raw_probs = [sigmoid(z) for z in logits]
    cal_probs = apply_temperature(logits, temperature)
    labels = [m["label"] for m in metadata]

    records = []
    for meta, z, rp, cp in zip(metadata, logits, raw_probs, cal_probs):
        records.append({
            **meta,
            "observed_report_count": meta["expected_report_count"],
            "raw_logit": z,
            "raw_probability": rp,
            "attack_score": cp,
            "missing_score_reason": None,
        })

    # Family recall at reference 0.5 threshold and partial-tail vs full breakdown
    by_family: dict[str, list[dict]] = defaultdict(list)
    for rec in records:
        by_family[rec["attack_category"]].append(rec)
    family_summary = {}
    for cat in sorted(by_family):
        items = by_family[cat]
        mean_score = sum(r["attack_score"] for r in items) / len(items)
        pred_attack_05 = sum(1 for r in items if r["attack_score"] >= 0.5)
        family_summary[cat] = {
            "window_count": len(items),
            "mean_calibrated_score": mean_score,
            "predicted_attack_at_0_5": pred_attack_05,
            "rate_at_0_5": pred_attack_05 / len(items),
        }

    full_idx = [i for i, r in enumerate(records) if not r["is_partial"]]
    tail_idx = [i for i, r in enumerate(records) if r["is_partial"]]
    tail_summary = None
    if tail_idx:
        tail_probs = [cal_probs[i] for i in tail_idx]
        tail_labels = [labels[i] for i in tail_idx]
        tail_summary = summarize_binary_metrics(tail_probs, tail_labels, threshold=0.5, n_bins=5)

    metrics = {
        "uncalibrated_window_metrics": summarize_binary_metrics(raw_probs, labels, threshold=0.5, n_bins=10),
        "calibrated_window_metrics": summarize_binary_metrics(cal_probs, labels, threshold=0.5, n_bins=10),
        "full_windows_metrics": summarize_binary_metrics(
            [cal_probs[i] for i in full_idx],
            [labels[i] for i in full_idx],
            threshold=0.5,
            n_bins=10,
        ),
        "partial_tail_metrics": tail_summary,
        "per_category_summary": family_summary,
    }
    return records, metrics


def run_grouped_cv(
    dev_data: dict,
    *,
    model_type: str = "gru",
    features: tuple[str, ...] = CANONICAL_FEATURES,
    hidden_size: int = 32,
    layers: int = 1,
    dropout: float = 0.0,
    lr: float = 1e-3,
    weight_decay: float = 0.0,
    batch_size: int = 64,
    epochs: int = 25,
    seed: int = 42,
    pos_weight: float | None = None,
    pos_weight_mode: str = "none",
) -> dict:
    """Run EP-5 3-fold grouped CV inside outer train, fitting preprocessing per fold."""
    rows = dev_data["rows"]
    refs = dev_data["refs"]
    splits = dev_data["splits"]
    train_windows = dev_data["windows_by_partition"]["train"]

    fold_results = []
    oof_logits_best: list[float] = []
    oof_labels: list[int] = []
    oof_metadata: list[dict] = []

    for fold_info in splits["cv_folds"]:
        fold_id = fold_info["fold"]
        fit_groups = set(fold_info["fit_group_ids"])
        held_groups = set(fold_info["heldout_group_ids"])
        if fit_groups & held_groups:
            raise ValueError(f"CV fold {fold_id} group leakage")

        fit_ws = [w for w in train_windows if w["provisional_group_id"] in fit_groups]
        held_ws = [w for w in train_windows if w["provisional_group_id"] in held_groups]

        fit_seqs, fit_labels, fit_ids, _ = validate_and_collect_windows(rows, fit_ws, refs, features)
        held_seqs, held_labels, _, held_meta = validate_and_collect_windows(rows, held_ws, refs, features)

        fold_scaler = fit_standardizer(rows, fit_ids, features, fit_scope=f"train_cv_fold_{fold_id}")
        x_fit, len_fit, y_fit = encode_windows_with_scaler(rows, fit_seqs, fit_labels, fold_scaler)
        x_held, len_held, y_held = encode_windows_with_scaler(rows, held_seqs, held_labels, fold_scaler)

        trained = train_and_track_epochs(
            x_fit,
            len_fit,
            y_fit,
            x_held,
            len_held,
            y_held,
            model_type=model_type,
            input_size=len(features),
            hidden_size=hidden_size,
            layers=layers,
            dropout=dropout,
            lr=lr,
            weight_decay=weight_decay,
            batch_size=batch_size,
            epochs=epochs,
            seed=seed + fold_id,
            pos_weight=pos_weight,
            pos_weight_mode=pos_weight_mode,
        )

        best_model = build_model(model_type, input_size=len(features), hidden_size=hidden_size, layers=layers, dropout=dropout)
        best_model.load_state_dict(trained["best_model_state"])
        best_logits = predict_logits(best_model, x_held, len_held)
        best_probs = [sigmoid(z) for z in best_logits]

        oof_logits_best.extend(best_logits)
        oof_labels.extend(held_labels)
        oof_metadata.extend(held_meta)

        fold_results.append({
            "fold": fold_id,
            "primary_fit_category_counts": fold_info["primary_fit_category_counts"],
            "primary_heldout_category_counts": fold_info["primary_heldout_category_counts"],
            "fit_reports": len(fit_ids),
            "fit_windows": len(fit_seqs),
            "heldout_windows": len(held_seqs),
            "effective_pos_weight": trained["effective_pos_weight"],
            "best_epoch": trained["best_epoch"],
            "best_validation_loss": trained["best_validation_loss"],
            "final_training_loss": trained["history"][-1]["training_loss"],
            "final_validation_loss": trained["history"][-1]["validation_loss"],
            "best_heldout_roc_auc": roc_auc_binary(best_probs, held_labels),
            "best_heldout_ap": average_precision_binary(best_probs, held_labels),
            "history": trained["history"],
        })

    cv_median_best_epoch = sorted(f["best_epoch"] for f in fold_results)[len(fold_results) // 2]
    calibrator = fit_temperature(oof_logits_best, oof_labels)
    oof_records, oof_metrics = _evaluate_window_predictions(oof_metadata, oof_logits_best, calibrator["temperature"])
    oof_file_proxy = compute_file_proxy_summary(oof_records)

    return {
        "cv_folds": len(fold_results),
        "cv_median_best_epoch": cv_median_best_epoch,
        "fold_support_caveat": "CV fold 1 primary fitting groups lack DoS; fold heldout lacks DDoS (EP-5).",
        "folds": fold_results,
        "oof_temperature_calibrator": calibrator,
        "oof_window_metrics": oof_metrics,
        "oof_file_proxy_summary": oof_file_proxy,
    }


def _verify_input_hashes(project: Path, source_snapshot: list[dict], parent_hashes: dict[str, str]) -> None:
    for item in source_snapshot:
        if sha256(project / "data/radio" / item["path"]) != item["sha256"]:
            raise ValueError(f"Raw input changed: {item['path']}")
    for name, digest in parent_hashes.items():
        if sha256(project / "results" / name) != digest:
            raise ValueError(f"Parent manifest changed: {name}")


def run_pipeline(
    project: Path,
    output: Path,
    *,
    model_type: str = "gru",
    features: tuple[str, ...] = CANONICAL_FEATURES,
    hidden_size: int = 32,
    layers: int = 1,
    dropout: float = 0.0,
    lr: float = 1e-3,
    weight_decay: float = 0.0,
    batch_size: int = 64,
    epochs: int = 25,
    seed: int = 42,
    pos_weight: float | None = None,
    pos_weight_mode: str = "none",
    checkpoint_selection: str = "best_val_loss",
    model_id: str = "gru_ep1_ep5_v1",
) -> dict:
    """Execute full training-CV + outer train/validation pipeline and save artifacts."""
    project = project.resolve()
    output = output.resolve()
    if output.exists() or output.is_relative_to(project / "data"):
        raise ValueError("Output directory must not exist and must be outside data/")
    if checkpoint_selection not in ("best_val_loss", "cv_median_epoch", "final_epoch"):
        raise ValueError("checkpoint_selection must be 'best_val_loss', 'cv_median_epoch', or 'final_epoch'")

    validate_feature_order(features)
    dev_data = load_dev_data(project, features=features)
    rows = dev_data["rows"]
    refs = dev_data["refs"]

    cv_summary = run_grouped_cv(
        dev_data,
        model_type=model_type,
        features=features,
        hidden_size=hidden_size,
        layers=layers,
        dropout=dropout,
        lr=lr,
        weight_decay=weight_decay,
        batch_size=batch_size,
        epochs=epochs,
        seed=seed,
        pos_weight=pos_weight,
        pos_weight_mode=pos_weight_mode,
    )
    temperature = cv_summary["oof_temperature_calibrator"]["temperature"]
    cv_median_epoch = cv_summary["cv_median_best_epoch"]

    # Outer training (strictly outer train for scaler & weight fitting; outer val for epoch tracking)
    train_ws = dev_data["windows_by_partition"]["train"]
    val_ws = dev_data["windows_by_partition"]["validation"]
    tr_seqs, tr_labels, tr_ids, _ = validate_and_collect_windows(rows, train_ws, refs, features)
    va_seqs, va_labels, va_ids, va_meta = validate_and_collect_windows(rows, val_ws, refs, features)

    outer_scaler = fit_standardizer(rows, tr_ids, features, fit_scope="primary outer train only")
    x_tr, len_tr, y_tr = encode_windows_with_scaler(rows, tr_seqs, tr_labels, outer_scaler)
    x_va, len_va, y_va = encode_windows_with_scaler(rows, va_seqs, va_labels, outer_scaler)

    outer_trained = train_and_track_epochs(
        x_tr,
        len_tr,
        y_tr,
        x_va,
        len_va,
        y_va,
        model_type=model_type,
        input_size=len(features),
        hidden_size=hidden_size,
        layers=layers,
        dropout=dropout,
        lr=lr,
        weight_decay=weight_decay,
        batch_size=batch_size,
        epochs=epochs,
        seed=seed,
        pos_weight=pos_weight,
        pos_weight_mode=pos_weight_mode,
        target_epoch=cv_median_epoch,
    )

    _verify_input_hashes(project, dev_data["source_snapshot"], dev_data["parent_sha256"])

    model_family = outer_trained["model"].__class__.__name__
    config = {
        "model_id": model_id,
        "model_type": model_type,
        "model_family": model_family,
        "interface_version": INTERFACE_VERSION,
        "features": list(features),
        "input_size": len(features),
        "max_reports": MAX_WINDOW_REPORTS,
        "min_supported_length": 1,
        "supports_partial_windows": True,
        "hidden_size": hidden_size,
        "layers": layers,
        "dropout": dropout,
        "bidirectional": False,
        "loss": "BCEWithLogitsLoss",
        "pos_weight_mode": pos_weight_mode,
        "pos_weight": outer_trained["effective_pos_weight"],
        "optimizer": "Adam",
        "learning_rate": lr,
        "weight_decay": weight_decay,
        "batch_size": batch_size,
        "epochs": epochs,
        "cv_median_best_epoch": cv_median_epoch,
        "checkpoint_selection": checkpoint_selection,
        "seed": seed,
        "device": "cpu",
        "deterministic_algorithms": True,
    }

    output.mkdir(parents=True, exist_ok=False)
    config_path = output / "config.json"
    config_path.write_text(json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    config_sha = sha256(config_path)

    best_ckpt_path = output / "checkpoint_best_val.pt"
    cv_ckpt_path = output / "checkpoint_cv_median_epoch.pt"
    final_ckpt_path = output / "checkpoint_epoch_final.pt"
    torch.save(
        {
            "model_state_dict": outer_trained["best_model_state"],
            "optimizer_state_dict": outer_trained["best_optimizer_state"],
            "config": config,
            "scaler": outer_scaler,
            "calibrator": cv_summary["oof_temperature_calibrator"],
            "epoch": outer_trained["best_epoch"],
            "validation_loss": outer_trained["best_validation_loss"],
        },
        best_ckpt_path,
    )
    torch.save(
        {
            "model_state_dict": outer_trained["target_model_state"],
            "optimizer_state_dict": outer_trained["target_optimizer_state"],
            "config": config,
            "scaler": outer_scaler,
            "calibrator": cv_summary["oof_temperature_calibrator"],
            "epoch": cv_median_epoch,
            "validation_loss": outer_trained["history"][cv_median_epoch - 1]["validation_loss"],
        },
        cv_ckpt_path,
    )
    torch.save(
        {
            "model_state_dict": outer_trained["final_model_state"],
            "optimizer_state_dict": outer_trained["optimizer"].state_dict(),
            "config": config,
            "scaler": outer_scaler,
            "calibrator": cv_summary["oof_temperature_calibrator"],
            "epoch": epochs,
            "validation_loss": outer_trained["history"][-1]["validation_loss"],
        },
        final_ckpt_path,
    )

    if checkpoint_selection == "best_val_loss":
        selected_ckpt_path = best_ckpt_path
        selected_epoch = outer_trained["best_epoch"]
        expected_param_hash = parameter_hash_from_state(outer_trained["best_model_state"])
    elif checkpoint_selection == "cv_median_epoch":
        selected_ckpt_path = cv_ckpt_path
        selected_epoch = cv_median_epoch
        expected_param_hash = parameter_hash_from_state(outer_trained["target_model_state"])
    else:
        selected_ckpt_path = final_ckpt_path
        selected_epoch = epochs
        expected_param_hash = outer_trained["final_parameter_sha256"]

    selected_model = build_model(model_type, input_size=len(features), hidden_size=hidden_size, layers=layers, dropout=dropout)
    loaded_payload = torch.load(selected_ckpt_path, map_location="cpu", weights_only=True)
    selected_model.load_state_dict(loaded_payload["model_state_dict"])
    selected_param_hash = parameter_hash(selected_model)
    if selected_param_hash != expected_param_hash:
        raise ValueError("Selected checkpoint reload hash mismatch")

    val_logits = predict_logits(selected_model, x_va, len_va)
    val_records, val_window_metrics = _evaluate_window_predictions(va_meta, val_logits, temperature)
    val_file_proxy = compute_file_proxy_summary(val_records)
    val_temp_diag = fit_temperature(val_logits, [m["label"] for m in va_meta])

    selected_ckpt_sha = sha256(selected_ckpt_path)
    code_sha = sha256(Path(__file__))
    export_payload = {
        "schema_version": INTERFACE_VERSION,
        "model_id": model_id,
        "model_family": model_family,
        "feature_names": list(features),
        "min_supported_length": 1,
        "supports_partial_windows": True,
        "score_type": "calibrated_probability",
        "score_direction": "higher_is_more_attack",
        "calibrator": {
            "method": "temperature_scaling",
            "fit_partition": "train_cv_oof",
            "temperature": temperature,
        },
        "partition_evaluated": "validation",
        "test_partition_untouched": True,
        "independence_limitation": "provisional source-file groups; capture independence unverified",
        "parent_sha256": dev_data["parent_sha256"],
        "config_sha256": config_sha,
        "checkpoint_sha256": selected_ckpt_sha,
        "code_sha256": code_sha,
        "window_predictions": val_records,
        "file_proxy_predictions": val_file_proxy["groups"],
    }
    validate_score_export(export_payload, [w["window_id"] for w in val_ws])

    (output / "training_log.jsonl").write_text(
        "".join(json.dumps(r, sort_keys=True) + "\n" for r in outer_trained["history"]),
        encoding="utf-8",
    )
    (output / "cv_summary.json").write_text(
        json.dumps(cv_summary, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    (output / "validation_predictions.json").write_text(
        json.dumps(export_payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )

    best_epoch_rec = outer_trained["history"][outer_trained["best_epoch"] - 1]
    selected_epoch_rec = outer_trained["history"][selected_epoch - 1]
    final_epoch_rec = outer_trained["history"][-1]
    evidence = {
        "experiment": f"{model_family} training pipeline, OOF calibration, and validation evaluation (held-out test untouched)",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "config": config,
        "config_sha256": config_sha,
        "scaler": outer_scaler,
        "calibrator": cv_summary["oof_temperature_calibrator"],
        "validation_temperature_diagnostic_insample": val_temp_diag,
        "history": outer_trained["history"],
        "learning_behavior": {
            "epoch_1_training_loss": outer_trained["history"][0]["training_loss"],
            "epoch_1_validation_loss": outer_trained["history"][0]["validation_loss"],
            "cv_median_best_epoch": cv_median_epoch,
            "best_epoch": outer_trained["best_epoch"],
            "best_epoch_training_loss": best_epoch_rec["training_loss"],
            "best_epoch_validation_loss": best_epoch_rec["validation_loss"],
            "selected_epoch": selected_epoch,
            "selected_epoch_training_loss": selected_epoch_rec["training_loss"],
            "selected_epoch_validation_loss": selected_epoch_rec["validation_loss"],
            "final_epoch": epochs,
            "final_epoch_training_loss": final_epoch_rec["training_loss"],
            "final_epoch_validation_loss": final_epoch_rec["validation_loss"],
            "generalization_gap_at_selected": selected_epoch_rec["validation_loss"] - selected_epoch_rec["training_loss"],
        },
        "validation_evaluation": {
            "window_level": val_window_metrics,
            "file_proxy_level": val_file_proxy,
        },
        "cv_summary_overview": {
            "cv_median_best_epoch": cv_median_epoch,
            "folds": [
                {k: v for k, v in f.items() if k != "history"}
                for f in cv_summary["folds"]
            ],
            "oof_window_ap": cv_summary["oof_window_metrics"]["calibrated_window_metrics"]["ap"],
            "oof_window_roc_auc": cv_summary["oof_window_metrics"]["calibrated_window_metrics"]["roc_auc"],
            "oof_window_ece": cv_summary["oof_window_metrics"]["calibrated_window_metrics"]["ece"],
            "oof_file_proxy_ap": cv_summary["oof_file_proxy_summary"]["file_proxy_ap"],
            "oof_file_proxy_roc_auc": cv_summary["oof_file_proxy_summary"]["file_proxy_roc_auc"],
        },
        "data_audit": {
            "test_partition_untouched": True,
            "training_reports": len(tr_ids),
            "training_windows": len(tr_seqs),
            "training_class_counts": dict(Counter(tr_labels)),
            "validation_reports": len(va_ids),
            "validation_windows": len(va_seqs),
            "validation_class_counts": dict(Counter(va_labels)),
            "validation_partial_tails": sum(1 for m in va_meta if m["is_partial"]),
            "parent_sha256": dev_data["parent_sha256"],
        },
        "checkpoints": {
            "selected": selected_ckpt_path.name,
            "best_val_sha256": sha256(best_ckpt_path),
            "cv_median_sha256": sha256(cv_ckpt_path),
            "final_sha256": sha256(final_ckpt_path),
            "selected_parameter_sha256": selected_param_hash,
            "checkpoint_reload_verified": True,
        },
        "limitations": [
            "Provisional source-file grouping (EP-2) does not establish independent captures.",
            "Validation contains only 2 Benign source-file groups; very low FPR cannot be claimed.",
            "Primary temporal cohort omits 1,540 secondary non-temporal DoS_ACK/DoS_SYN rows (EP-1).",
            "Held-out test partition (8 primary groups / 899 windows) was never loaded or evaluated.",
        ],
        "environment": {
            "python": sys.version,
            "torch": str(torch.__version__),
            "platform": platform.platform(),
        },
        "code_sha256": code_sha,
    }
    (output / "training_evidence.json").write_text(
        json.dumps(evidence, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return evidence


def parameter_hash_from_state(state_dict: dict[str, torch.Tensor]) -> str:
    digest = hashlib.sha256()
    for name, param in state_dict.items():
        digest.update(name.encode("utf-8"))
        digest.update(bytes(param.detach().cpu().contiguous().view(torch.uint8).flatten().tolist()))
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model-type", choices=("gru", "tcn", "row_linear"), default="gru")
    parser.add_argument("--epochs", type=int, default=25)
    parser.add_argument("--hidden-size", type=int, default=32)
    parser.add_argument("--layers", type=int, default=1)
    parser.add_argument("--dropout", type=float, default=0.0)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--weight-decay", type=float, default=0.0)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--pos-weight", type=float, default=None)
    parser.add_argument("--pos-weight-mode", choices=("none", "balanced"), default="none")
    parser.add_argument(
        "--checkpoint-selection",
        choices=("best_val_loss", "cv_median_epoch", "final_epoch"),
        default="best_val_loss",
    )
    parser.add_argument("--model-id", type=str, default="gru_ep1_ep5_v1")
    args = parser.parse_args()

    evidence = run_pipeline(
        args.project,
        args.output,
        model_type=args.model_type,
        hidden_size=args.hidden_size,
        layers=args.layers,
        dropout=args.dropout,
        lr=args.lr,
        weight_decay=args.weight_decay,
        batch_size=args.batch_size,
        epochs=args.epochs,
        seed=args.seed,
        pos_weight=args.pos_weight,
        pos_weight_mode=args.pos_weight_mode,
        checkpoint_selection=args.checkpoint_selection,
        model_id=args.model_id,
    )
    print(json.dumps({
        "output": str(args.output),
        "model_type": args.model_type,
        "learning_behavior": evidence["learning_behavior"],
        "calibrator": evidence["calibrator"],
        "validation_window_ap": evidence["validation_evaluation"]["window_level"]["calibrated_window_metrics"]["ap"]["value"],
        "validation_window_roc_auc": evidence["validation_evaluation"]["window_level"]["calibrated_window_metrics"]["roc_auc"]["value"],
        "validation_window_ece": evidence["validation_evaluation"]["window_level"]["calibrated_window_metrics"]["ece"],
        "validation_file_proxy_ap": evidence["validation_evaluation"]["file_proxy_level"]["file_proxy_ap"]["value"],
        "validation_file_proxy_roc_auc": evidence["validation_evaluation"]["file_proxy_level"]["file_proxy_roc_auc"]["value"],
        "test_partition_untouched": evidence["data_audit"]["test_partition_untouched"],
    }, indent=2))


if __name__ == "__main__":
    main()
