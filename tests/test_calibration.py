"""Tests for probability calibration, ranking metrics, and EP-6 threshold selection."""

import math
import pytest

from reliability.calibration import (
    apply_temperature,
    average_precision_binary,
    binary_nll_from_logits,
    brier_score,
    expected_calibration_error,
    fit_temperature,
    roc_auc_binary,
    select_validation_threshold,
    sigmoid,
)


def test_temperature_scaling_reduces_overconfident_nll():
    # Overconfident logits: wrong sign / high magnitude corrected by T > 1
    logits = [-6.0, -3.0, -1.0, 1.0, 3.0, 6.0, 4.0, -4.0]
    labels = [0, 0, 1, 0, 1, 1, 0, 1]
    before_nll = binary_nll_from_logits(logits, labels)
    fit = fit_temperature(logits, labels)
    assert fit["temperature"] > 1.0
    assert fit["nll_after"] < before_nll

    probs = apply_temperature(logits, fit["temperature"])
    assert all(0.0 < p < 1.0 for p in probs)
    assert math.isclose(probs[0], sigmoid(logits[0] / fit["temperature"]), rel_tol=1e-12)


def test_calibration_requires_both_classes():
    with pytest.raises(ValueError):
        fit_temperature([1.0, 2.0], [1, 1])


def test_roc_auc_and_ap_match_sklearn_including_ties():
    sklearn_metrics = pytest.importorskip("sklearn.metrics")
    scores = [0.9, 0.7, 0.7, 0.4, 0.2, 0.2, 0.1]
    labels = [1, 1, 0, 1, 0, 1, 0]
    auc = roc_auc_binary(scores, labels)
    ap = average_precision_binary(scores, labels)
    assert math.isclose(auc["value"], sklearn_metrics.roc_auc_score(labels, scores), abs_tol=1e-12)
    assert math.isclose(ap["value"], sklearn_metrics.average_precision_score(labels, scores), abs_tol=1e-12)


def test_one_class_metrics_return_explicit_na_reasons():
    assert roc_auc_binary([0.2, 0.8], [0, 0]) == {"value": None, "na_reason": "NO_POSITIVES"}
    assert average_precision_binary([0.2, 0.8], [1, 1]) == {"value": None, "na_reason": "NO_NEGATIVES"}


def test_ece_brier_and_ep6_threshold_tie_breaking():
    probs = [0.1, 0.2, 0.8, 0.9]
    labels = [0, 0, 1, 1]
    assert brier_score(probs, labels) < 0.03
    ece = expected_calibration_error(probs, labels, n_bins=5)
    assert 0.0 <= ece["ece"] <= 1.0

    # Scores [0.1, 0.3, 0.7, 0.9] -> thresholds 0.31..0.7 give U=1.0; EP-6 breaks ties by larger threshold (0.7)
    sel = select_validation_threshold([0.1, 0.3, 0.7, 0.9], [0, 0, 1, 1])
    assert sel["utility"] == 1.0
    assert sel["threshold"] == 0.7
