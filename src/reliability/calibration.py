"""Probability calibration and validation evaluation metrics (EP-6 / Nitendra).

Pure standard-library math implementation so evaluation/calibration tests run
deterministically without optional heavy dependencies. Implements:
- Overflow-safe logistic sigmoid and binary cross-entropy (NLL)
- 1D Temperature Scaling fitted strictly on supplied development logits
- Brier score and Expected Calibration Error (ECE / MCE + reliability bins)
- Exact step-function Average Precision (AP) and ROC-AUC with EP-6 NA reasons
- EP-6 validation-only equal-class utility threshold selection
"""

from __future__ import annotations

from collections.abc import Sequence
import math


def _validate_binary_pairs(values: Sequence[float], labels: Sequence[int], name: str) -> tuple[list[float], list[int]]:
    if len(values) != len(labels):
        raise ValueError(f"{name} and labels lengths differ")
    if not values:
        raise ValueError(f"{name} must be nonempty")
    clean_vals = []
    clean_labels = []
    for v, y in zip(values, labels):
        if type(v) not in (int, float) or not math.isfinite(v):
            raise ValueError(f"Non-finite value in {name}")
        if type(y) is not int or y not in (0, 1):
            raise ValueError("Labels must be integer 0 or 1")
        clean_vals.append(float(v))
        clean_labels.append(y)
    return clean_vals, clean_labels


def sigmoid(logit: float) -> float:
    """Numerically stable logistic sigmoid."""
    if logit >= 0:
        z = math.exp(-logit)
        return 1.0 / (1.0 + z)
    z = math.exp(logit)
    return z / (1.0 + z)


def _softplus(u: float) -> float:
    if u >= 0:
        return u + math.log1p(math.exp(-u))
    return math.log1p(math.exp(u))


def binary_nll_from_logits(logits: Sequence[float], labels: Sequence[int]) -> float:
    """Mean binary cross-entropy loss computed directly from raw logits."""
    zs, ys = _validate_binary_pairs(logits, labels, "logits")
    total = sum(_softplus(z) - y * z for z, y in zip(zs, ys))
    return total / len(zs)


def binary_nll_from_probs(probs: Sequence[float], labels: Sequence[int], eps: float = 1e-12) -> float:
    """Mean binary cross-entropy loss from predicted probabilities in [0, 1]."""
    ps, ys = _validate_binary_pairs(probs, labels, "probs")
    total = 0.0
    for p, y in zip(ps, ys):
        if p < 0.0 or p > 1.0:
            raise ValueError("Probabilities must lie in [0, 1]")
        clipped = min(max(p, eps), 1.0 - eps)
        total -= y * math.log(clipped) + (1 - y) * math.log(1.0 - clipped)
    return total / len(ps)


def brier_score(probs: Sequence[float], labels: Sequence[int]) -> float:
    """Mean squared error of probability forecasts."""
    ps, ys = _validate_binary_pairs(probs, labels, "probs")
    for p in ps:
        if p < 0.0 or p > 1.0:
            raise ValueError("Probabilities must lie in [0, 1]")
    return sum((p - y) ** 2 for p, y in zip(ps, ys)) / len(ps)


def expected_calibration_error(probs: Sequence[float], labels: Sequence[int], n_bins: int = 10) -> dict:
    """Compute ECE, MCE, and equal-width reliability bin statistics."""
    if type(n_bins) is not int or n_bins < 2:
        raise ValueError("n_bins must be an integer >= 2")
    ps, ys = _validate_binary_pairs(probs, labels, "probs")
    for p in ps:
        if p < 0.0 or p > 1.0:
            raise ValueError("Probabilities must lie in [0, 1]")

    bins = [[] for _ in range(n_bins)]
    for p, y in zip(ps, ys):
        idx = min(int(p * n_bins), n_bins - 1)
        bins[idx].append((p, y))

    n = len(ps)
    ece = 0.0
    mce = 0.0
    bin_rows = []
    for i, bucket in enumerate(bins):
        low = i / n_bins
        high = (i + 1) / n_bins
        if not bucket:
            bin_rows.append({
                "bin": i, "lower": low, "upper": high, "count": 0,
                "mean_confidence": None, "empirical_positive_rate": None, "abs_gap": None,
            })
            continue
        conf = sum(p for p, _ in bucket) / len(bucket)
        acc = sum(y for _, y in bucket) / len(bucket)
        gap = abs(acc - conf)
        ece += (len(bucket) / n) * gap
        mce = max(mce, gap)
        bin_rows.append({
            "bin": i, "lower": low, "upper": high, "count": len(bucket),
            "mean_confidence": conf, "empirical_positive_rate": acc, "abs_gap": gap,
        })
    return {"ece": ece, "mce": mce, "n_bins": n_bins, "bins": bin_rows}


def fit_temperature(
    logits: Sequence[float],
    labels: Sequence[int],
    min_temp: float = 0.05,
    max_temp: float = 20.0,
) -> dict:
    """Fit scalar temperature T > 0 minimizing binary NLL on logits (convex in 1/T).

    Uses coarse grid + golden-section search in inverse-temperature alpha = 1/T
    for guaranteed deterministic convergence without external optimizers.
    """
    if not (0.0 < min_temp < max_temp):
        raise ValueError("Require 0 < min_temp < max_temp")
    zs, ys = _validate_binary_pairs(logits, labels, "logits")
    if len(set(ys)) < 2:
        raise ValueError("Temperature fitting requires both binary classes")

    def loss_at_alpha(alpha: float) -> float:
        return sum(_softplus(alpha * z) - y * alpha * z for z, y in zip(zs, ys)) / len(zs)

    alpha_low = 1.0 / max_temp
    alpha_high = 1.0 / min_temp
    grid_n = 200
    step = (math.log(alpha_high) - math.log(alpha_low)) / grid_n
    best_i = min(range(grid_n + 1), key=lambda i: loss_at_alpha(math.exp(math.log(alpha_low) + i * step)))
    lo = math.exp(math.log(alpha_low) + max(0, best_i - 1) * step)
    hi = math.exp(math.log(alpha_low) + min(grid_n, best_i + 1) * step)

    phi = (math.sqrt(5.0) - 1.0) / 2.0
    c = hi - phi * (hi - lo)
    d = lo + phi * (hi - lo)
    fc, fd = loss_at_alpha(c), loss_at_alpha(d)
    for _ in range(80):
        if fc < fd:
            hi, d, fd = d, c, fc
            c = hi - phi * (hi - lo)
            fc = loss_at_alpha(c)
        else:
            lo, c, fc = c, d, fd
            d = lo + phi * (hi - lo)
            fd = loss_at_alpha(d)
    best_alpha = 0.5 * (lo + hi)
    best_temp = 1.0 / best_alpha
    nll_before = binary_nll_from_logits(zs, ys)
    nll_after = loss_at_alpha(best_alpha)
    return {
        "method": "temperature_scaling",
        "temperature": best_temp,
        "inverse_temperature": best_alpha,
        "fit_count": len(zs),
        "nll_before": nll_before,
        "nll_after": nll_after,
    }


def apply_temperature(logits: Sequence[float], temperature: float) -> list[float]:
    """Convert raw logits to calibrated probabilities sigmoid(logit / T)."""
    if type(temperature) not in (int, float) or not math.isfinite(temperature) or temperature <= 0:
        raise ValueError("temperature must be a positive finite number")
    probs = []
    for z in logits:
        if type(z) not in (int, float) or not math.isfinite(z):
            raise ValueError("All logits must be finite numbers")
        probs.append(sigmoid(float(z) / float(temperature)))
    return probs


def roc_auc_binary(scores: Sequence[float], labels: Sequence[int]) -> dict:
    """Exact ROC-AUC handling score ties via average rank, with EP-6 NA reasons."""
    xs, ys = _validate_binary_pairs(scores, labels, "scores")
    n_pos = sum(ys)
    n_neg = len(ys) - n_pos
    if n_pos == 0:
        return {"value": None, "na_reason": "NO_POSITIVES"}
    if n_neg == 0:
        return {"value": None, "na_reason": "NO_NEGATIVES"}

    paired = sorted(zip(xs, ys), key=lambda pair: pair[0])
    rank_sum_pos = 0.0
    i = 0
    while i < len(paired):
        j = i + 1
        while j < len(paired) and paired[j][0] == paired[i][0]:
            j += 1
        avg_rank = 0.5 * ((i + 1) + j)
        pos_in_group = sum(y for _, y in paired[i:j])
        rank_sum_pos += pos_in_group * avg_rank
        i = j
    auc = (rank_sum_pos - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg)
    return {"value": auc, "na_reason": None}


def average_precision_binary(scores: Sequence[float], labels: Sequence[int]) -> dict:
    """Exact step-function Average Precision matching sklearn AP, with EP-6 NA reasons."""
    xs, ys = _validate_binary_pairs(scores, labels, "scores")
    n_pos = sum(ys)
    n_neg = len(ys) - n_pos
    if n_pos == 0:
        return {"value": None, "na_reason": "NO_POSITIVES"}
    if n_neg == 0:
        return {"value": None, "na_reason": "NO_NEGATIVES"}

    paired = sorted(zip(xs, ys), key=lambda pair: pair[0], reverse=True)
    tp = fp = 0
    prev_recall = 0.0
    ap = 0.0
    i = 0
    while i < len(paired):
        j = i + 1
        while j < len(paired) and paired[j][0] == paired[i][0]:
            j += 1
        tp += sum(y for _, y in paired[i:j])
        fp += (j - i) - sum(y for _, y in paired[i:j])
        recall = tp / n_pos
        precision = tp / (tp + fp)
        ap += (recall - prev_recall) * precision
        prev_recall = recall
        i = j
    return {"value": ap, "na_reason": None}


def select_validation_threshold(scores: Sequence[float], labels: Sequence[int]) -> dict:
    """Select tau maximizing equal-class utility U = 0.5 * (TP/N_A + TN/N_B) per EP-6.

    Predicts ATTACK for s >= tau; considers distinct observed scores plus an
    all-benign upper boundary; breaks utility ties by choosing the larger threshold.
    """
    xs, ys = _validate_binary_pairs(scores, labels, "scores")
    n_pos = sum(ys)
    n_neg = len(ys) - n_pos
    if n_pos == 0 or n_neg == 0:
        return {
            "threshold": None,
            "utility": None,
            "na_reason": "NO_POSITIVES" if n_pos == 0 else "NO_NEGATIVES",
            "candidates": [],
        }

    distinct = sorted(set(xs))
    # Include an all-benign threshold strictly above max(xs).
    upper_bound = distinct[-1] + (abs(distinct[-1]) * 1e-6 + 1e-6)
    candidates_list = distinct + [upper_bound]

    best_u = -1.0
    best_tau = None
    best_counts = None
    records = []
    for tau in candidates_list:
        tp = sum(1 for s, y in zip(xs, ys) if s >= tau and y == 1)
        fp = sum(1 for s, y in zip(xs, ys) if s >= tau and y == 0)
        tn = n_neg - fp
        fn = n_pos - tp
        u = 0.5 * (tp / n_pos + tn / n_neg)
        records.append({"threshold": tau, "utility": u, "tp": tp, "fp": fp, "tn": tn, "fn": fn})
        if u > best_u or (math.isclose(u, best_u, rel_tol=0.0, abs_tol=1e-12) and (best_tau is None or tau > best_tau)):
            best_u = u
            best_tau = tau
            best_counts = {"TP": tp, "FP": fp, "TN": tn, "FN": fn}

    return {
        "threshold": best_tau,
        "utility": best_u,
        "na_reason": None,
        "counts": best_counts,
        "candidate_count": len(records),
    }


def summarize_binary_metrics(
    probs: Sequence[float],
    labels: Sequence[int],
    threshold: float = 0.5,
    n_bins: int = 10,
) -> dict:
    """Compute discrimination, calibration, and thresholded binary metrics."""
    ps, ys = _validate_binary_pairs(probs, labels, "probs")
    n_pos = sum(ys)
    n_neg = len(ys) - n_pos
    tp = sum(1 for p, y in zip(ps, ys) if p >= threshold and y == 1)
    fp = sum(1 for p, y in zip(ps, ys) if p >= threshold and y == 0)
    tn = n_neg - fp
    fn = n_pos - tp
    cal = expected_calibration_error(ps, ys, n_bins=n_bins)
    return {
        "support": {"total": len(ys), "attack": n_pos, "benign": n_neg},
        "roc_auc": roc_auc_binary(ps, ys),
        "ap": average_precision_binary(ps, ys),
        "nll": binary_nll_from_probs(ps, ys),
        "brier": brier_score(ps, ys),
        "ece": cal["ece"],
        "mce": cal["mce"],
        "calibration_bins": cal["bins"],
        "threshold_used": threshold,
        "counts": {"TP": tp, "FP": fp, "TN": tn, "FN": fn},
        "attack_recall": tp / n_pos if n_pos else None,
        "benign_fpr": fp / n_neg if n_neg else None,
        "balanced_accuracy": 0.5 * (tp / n_pos + tn / n_neg) if n_pos and n_neg else None,
    }
