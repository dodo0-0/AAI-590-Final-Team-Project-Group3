# Nitendra Workstream: Model Training, Calibration & Integration Handoff

**Date:** 2026-12-07  
**Owner:** Nitendra  
**Status:** Development pipeline, grouped CV, calibration, validation evaluation, and AP-2 interface proposal complete. **Held-out `test` partition remains 100% untouched.**

---

## 1. Completed Deliverables

| Deliverable | Implemented Artifacts | Verification |
| --- | --- | --- |
| **Model training pipeline** | [src/reliability/models.py](../src/reliability/models.py), [src/reliability/gru_pipeline.py](../src/reliability/gru_pipeline.py) | Training-only standardization (`float64` -> `float32`), 3-fold grouped CV inside `train`, per-epoch `train` & `validation` loss tracking across 25 epochs, deterministic CPU seeds (`seed=42`), verified SHA-256 checkpoint reload (`best_val_loss`, `cv_median_epoch`, `final_epoch`). |
| **Evaluation & calibration** | [src/reliability/calibration.py](../src/reliability/calibration.py), [results/model_comparison_2026-12-07/](../results/model_comparison_2026-12-07/comparison_summary.json) | 3-fold OOF temperature scaling (`fit_temperature`), ECE/MCE/Brier/NLL reliability evaluation, window-level & `file_proxy_*` ROC-AUC / AP, EP-6 equal-class utility `U`, full vs retained-tail breakdown, and per-attack-family diagnostics. |
| **Integration interface (AP-2)** | [docs/integration_interface_nitendra_marco.md](integration_interface_nitendra_marco.md), [src/reliability/model_interface.py](../src/reliability/model_interface.py) | Canonical 13-feature order, `window_id` & `database_rowid` slot alignment, `expected_report_count` vs `observed_report_count`, 3-layer pre-imputation masks (`grid_mask`, `report_available`, `kpi_valid`, `vendor_exposed_features`), and `nitendra_score_export_v1` export validators. |
| **Unit tests** | [tests/test_model_interface.py](../tests/test_model_interface.py), [tests/test_calibration.py](../tests/test_calibration.py), [tests/test_gru_pipeline.py](../tests/test_gru_pipeline.py) | Full project test suite: **107 passed** (`pytest -q tests`), covering padding invariance for `GRU`/`TCN`/`RowMeanLinear`, train-only scaling, mask validation, calibration, and EP-6 tie-breaking. |

---

## 2. Data Split Integrity & Leak Prevention

- Re-verified fixed EP-1–EP-5 manifests (`cohort_group_manifest_ep1_ep2_2026-11-15.json`, `window_manifest_ep1_ep4_2026-11-15.json`, `split_manifest_ep1_ep5_2026-11-15.json`) via `build_splits()` (`exact match: True`).
- SQLite queries load **only** `train` (`2,669` windows / `26,455` reports across 24 primary groups) and `validation` (`838` windows / `8,306` reports across 8 primary groups).
- The held-out `test` partition (`899` windows / `8,943` reports across 8 primary groups + 1 secondary group) is never queried, loaded, or scored (`test_partition_untouched: True` enforced in all artifacts and export validators).

---

## 3. Model Comparison: 3-Fold Grouped CV & Outer Validation

All four regularized/baseline models below selected their stopping epoch strictly via **3-fold grouped CV median best epoch** (`checkpoint_selection="cv_median_epoch"`), avoiding epoch tuning on outer validation. For comparison, the unregularized Assignment 5.1 baseline (`gru_baseline_25ep`) is included.

| Run | Architecture & Settings | Selected Epoch | CV OOF Win AUC / AP | CV OOF `file_proxy` AUC / AP | OOF Temp `T` | Val Win AUC / AP | Val NLL (Raw -> Cal) | Val ECE (Raw -> Cal) | Val `file_proxy` AUC / AP / `U` |
| --- | --- | ---: | --- | --- | ---: | --- | --- | --- | --- |
| `gru_baseline_25ep` | 1L GRU, h=32, do=0, wd=0 (`best_val_loss`) | 2 | 0.9041 / 0.9647 | 0.8241 / 0.9252 | 1.6460 | 0.9963 / 0.9993 | 0.1538 -> 0.2286 | 0.0919 -> 0.1608 | 1.0 / 1.0 / 1.0 |
| **`gru_reg_cv_ep`** | **2L GRU, h=16, do=0.2, wd=0.01 (`cv_median_epoch`)** | **10** | 0.9310 / 0.9776 | **1.0000 / 1.0000** | 1.3385 | 0.9408 / 0.9896 | 0.2502 -> **0.2437** | 0.0552 -> 0.0561 | 1.0 / 1.0 / 1.0 |
| `gru_reg_balanced` | 2L GRU, h=16, do=0.2, wd=0.01, `balanced` | 13 | **0.9384 / 0.9794** | 0.9907 / 0.9971 | 1.4120 | 0.9242 / 0.9869 | 0.2732 -> **0.2661** | 0.0579 -> 0.0677 | 1.0 / 1.0 / 1.0 |
| **`tcn_reg_cv_ep`** | **2L TCN, h=32, do=0.2, wd=0.01 (`cv_median_epoch`)** | **10** | 0.9357 / 0.9780 | 0.9537 / 0.9835 | 1.6549 | **0.9601 / 0.9926** | 0.1819 -> 0.1848 | 0.0307 -> **0.0250** | 1.0 / 1.0 / 1.0 |
| `row_linear_cv_ep` | Order-free linear mean, wd=0.01 (`cv_median_epoch`) | 25 | 0.8402 / 0.9439 | 0.9352 / 0.9753 | 1.1188 | 0.9982 / 0.9997 | 0.1509 -> 0.1644 | 0.1052 -> 0.1098 | 1.0 / 1.0 / 1.0 |

### Key Learning-Behavior & Calibration Insights
1. **Unregularized GRU overfits quickly:** In `gru_baseline_25ep`, validation loss reaches `0.1538` at Epoch 2 and worsens to `0.3214–0.4535` by Epochs 7–25 as training loss drops to `0.0302`.
2. **Regularization stabilizes CV and calibration:** `gru_reg_cv_ep` stabilized CV best epochs (`14, 10, 8`, median `10`), lifted OOF `file_proxy` ROC-AUC from `0.8241` to **`1.0000`**, and reduced validation calibrated ECE from `0.1608` to **`0.0561`**.
3. **TCN gives the strongest calibrated probabilities:** `tcn_reg_cv_ep` achieved the lowest OOF ECE (`0.0227`) and lowest calibrated validation ECE (**`0.0250`**) and NLL (**`0.1848`**) among sequence models.
4. **Why 3-fold CV is critical vs. 8-group validation:** Order-free `row_linear_cv_ep` drops to `0.8402` ROC-AUC (`0.1105` ECE) on 3-fold grouped CV across 24 groups, even though it scores `0.9982` on the 8 validation groups (which include only 2 Benign files). Sequence models (`GRU` / `TCN`) generalize far more reliably across unseen file groups.

---

## 4. Validation Breakdown for Lead Models (`gru_reg_cv_ep` & `tcn_reg_cv_ep`)

### Full Windows (821) vs. Retained Partial Tails (17)
- **`gru_reg_cv_ep` (calibrated, threshold `0.5`):**
  - Full windows (`821`): `ROC-AUC = 0.9416`, `AP = 0.9897`, `NLL = 0.2450`, `ECE = 0.0580`.
  - Retained tails (`17`: 15 attack, 2 benign): `ROC-AUC = 1.0000`, `AP = 1.0000`, `NLL = 0.1840`, `TP=15, FP=1, TN=1, FN=0`.
- **`tcn_reg_cv_ep` (calibrated, threshold `0.5`):**
  - Full windows (`821`): `ROC-AUC = 0.9595`, `AP = 0.9925`, `NLL = 0.1860`, `ECE = 0.0241`.
  - Retained tails (`17`: 15 attack, 2 benign): `ROC-AUC = 1.0000`, `AP = 1.0000`, `NLL = 0.1275`, `TP=15, FP=0, TN=2, FN=0`.

### Per-Category Validation Window Means (Calibrated Scores)
| Category (Windows) | `gru_reg_cv_ep` Mean Score (Rate >= 0.5) | `tcn_reg_cv_ep` Mean Score (Rate >= 0.5) |
| --- | --- | --- |
| Benign (`128`) | `0.5187` (`0.5234`) | `0.4284` (`0.3906`) |
| BruteForce (`75`) | `0.9499` (`1.0000`) | `0.9697` (`1.0000`) |
| DDoS (`372`) | `0.9113` (`0.9543`) | `0.9399` (`0.9624`) |
| DoS (`112`) | `0.8623` (`0.9196`) | `0.8946` (`0.9732`) |
| Probe (`113`) | `0.9465` (`1.0000`) | `0.9009` (`0.9912`) |
| Web Attacks (`38`) | `0.8968` (`0.9737`) | `0.8717` (`1.0000`) |

*(Note: At the EP-6 validation `file_proxy` operating threshold `tau = 0.9681` for `gru_reg_cv_ep` and `tau = 0.9977` for `tcn_reg_cv_ep`, both models separate all 6 Attack files from both Benign files with `U = 1.0`, `TP=6, TN=2, FP=0, FN=0`.)*

---

## 5. Retained Limitations (Must Accompany All Claims)
1. **File-group separation is not independent captures (EP-2):** Assessment-level scores remain `file_proxy_*` until verified capture/run IDs exist.
2. **Small Benign validation support:** Only 2 Benign validation source files (`benign_2.txt`, `benign_3.txt`); low operational FPR cannot be established from 2 groups.
3. **CV Fold 1 DoS gap (EP-5):** Primary fitting groups in Fold 1 lack `DoS` (sole primary training `DoS` group is held out in Fold 1).
4. **Primary cohort coverage (EP-1):** Excludes 1,540 secondary non-temporal `DoS_ACK`/`DoS_SYN` rows.
5. **Held-out `test` untouched:** All metrics above are 3-fold CV and outer `validation` only.

---

## 6. Next Agreements Needed with Gaurav & Marco
1. **Marco:** Review [docs/integration_interface_nitendra_marco.md](integration_interface_nitendra_marco.md) and confirm slot-aligned `report_available` / `kpi_valid` (`True`/`False`/`None`) mask export plus which of the 13 `CANONICAL_FEATURES` belong to each CAP-01/CAP-02 vendor profile.
2. **Gaurav:** Inspect `results/model_comparison_2026-12-07/gru_reg_cv_ep/validation_predictions.json` and `tcn_reg_cv_ep/validation_predictions.json` (`nitendra_score_export_v1`), confirm AP-2 schema + `supports_partial_windows = True` (`min_supported_length = 1`), and proceed with AP-3/AP-4 abstention selection on validation before unlocking `test`.
