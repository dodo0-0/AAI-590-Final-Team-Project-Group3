# Intrusion Detection with Vendor-Restricted O-RAN Telemetry

Reliability and Abstention under Limited Measurement Visibility

Gaurav SS | Marco Gonzalez Ortiz | Nitendra Tiwari

Results and Conclusion Draft | December 3, 2026

## 5 Results

### 5.1 Research question and present evidence

The project investigates how reliably intrusion detection can operate when O-RAN implementations expose only a restricted subset of telemetry, and when a detector should abstain. The working hypothesis is that some restricted measurement sets may retain useful detection information, while other sets may provide insufficient evidence for a reliable decision. The available results establish a reproducible data and training foundation, but do not yet test this hypothesis. No source-backed vendor restriction comparison, held-out model evaluation or empirical abstention evaluation has been completed in the inspected repository. The hypothesis is therefore neither supported nor disproved at this stage.

### 5.2 Data and evaluation pipeline findings

The NetsLab-5GORAN-IDD radio database contains 45,244 reports. Source/database reconciliation identified 43,704 reports with matching source metadata for the primary temporal cohort. The remaining 1,540 reports have uncertain clock/identity provenance and are retained separately for non-temporal diagnostics. This separation preserves the original data while preventing unsupported temporal interpretations. It also limits attack coverage: the current uncertain-clock DoS ACK/SYN examples do not contribute to primary temporal training.

The primary cohort was represented as 4,332 complete windows of ten reports and 74 partial tails, preserving source order and source/UE identity boundaries. The saved primary split contains 24 training, eight validation and eight test source-file groups, including six/two/two benign groups. These are provisional file groups; true capture independence remains unverified. Consequently, the current training demonstration is classified as a smoke test rather than an independent benchmark. Whole files remain together, identifiers and target metadata are excluded from model inputs, and preprocessing statistics are fitted only on training reports.

The EDA also produced a useful caution about telemetry reduction. The pooled correlation between downlink and uplink block-error rates was approximately 0.9755 in the primary cohort. However, the 38 primary files with defined correlation ranged from approximately 0.0230 to 0.9884; two additional files had undefined correlation because of constant input. A strong pooled relationship therefore does not establish that these measurements are interchangeable or that either can safely be removed. Dataset column presence and correlation also do not establish whether a particular vendor implementation exposes a measurement.

### 5.3 Executed GRU training demonstration

A custom randomly initialized PyTorch GRU completed one CPU training epoch on November 24, 2026. This implementation was prepared for an earlier assignment demonstration and is not a finalized project model. It used 13 numeric radio features, sequences of up to ten reports, one unidirectional GRU layer with 32 hidden units, zero dropout and a linear output producing one attack logit. The model contains 4,545 trainable parameters. Short tails were retained using packed sequence lengths, so padded values did not enter the recurrent computation (dodo0-0, 2026).

The feature order was dlMcs, dlBler, ulMcs, ulBler, phr, pcmax, rsrq, sinr, rsrp, rssi, cqi, pucchSnr and puschSnr. Means and population standard deviations were fitted on the 26,455 referenced training reports. Labels, timestamps, UE identifiers and unresolved byte counters were excluded from predictors. Training used unweighted BCEWithLogitsLoss, Adam with learning rate 0.001, batch size 64 and seed 42. Execution used Python 3.11.14 and PyTorch 2.9.1+cpu with one CPU thread. No pretrained weights were used.

| Observed training quantity | Recorded result |
| --- | --- |
| Training windows / provisional file groups | 2,669 / 24 |
| Benign / attack training windows | 615 / 2,054 |
| Retained partial training windows | 46 |
| Epochs / optimizer updates | 1 / 42 |
| Mean training binary cross entropy | 0.571900883934479 |
| Optimization-loop duration | 0.305 seconds |
| Checkpoint reload | Successful; parameter digest matched |

The recorded loss is the sample-weighted mean of minibatch losses encountered while weights were being updated. Finite loss and gradients, changed parameter hashes and successful checkpoint reloading demonstrate that optimization actually occurred. They do not establish useful classification performance. The reported duration excludes data preparation and checkpoint input/output and is not inference latency or an end-to-end throughput benchmark.

Only one epoch-level loss observation is available. Figure 1 displays that observation without an interpolated trend. No training accuracy, validation loss or accuracy curve was recorded. It is therefore not possible to determine convergence, overfitting or underfitting. The existing class imbalance also means that training loss alone is insufficient to judge attack detection. No model or hyperparameter comparison was executed, so no improvement from optimization choices is claimed.

### 5.4 Reliability and application implications

The strongest current evidence concerns pipeline integrity. The recorded training run checked group separation, report labels, within-window raw timestamp order and source/UE boundaries, and verified all 50 raw input hashes before and after execution. The earlier full test run passed 102 cases; the new notebook's three code cells also completed in a fresh kernel while verifying saved evidence. These are software and reproducibility checks, not estimates of detection accuracy.

There is no deployed application or measured user-facing inference workflow. End-to-end latency, sustained throughput and operational failure behavior remain unmeasured; no production readiness or absence of bugs can be inferred. Supporting components exist for completeness and abstention-aware outcome accounting, but an integrated policy with agreed required KPIs and numerical thresholds has not been evaluated.

For the intended security application, the relevant unanswered question is whether restricted visibility changes detection errors and decision coverage. A detector that rejects more cases could appear accurate on accepted cases while leaving attacks unresolved. The final evaluation therefore needs to report the full benign/attack truth against BENIGN/ATTACK/ABSTAIN outcomes, coverage and abstained attacks, alongside supported ranking metrics. These are planned analyses under the existing protocol, not measured results.

### 5.5 Evaluation and optimization work still pending

- Establish traceable telemetry capability profiles and agree how models handle unavailable required measurements. Label hypothetical feature restrictions explicitly rather than presenting them as verified vendor capabilities.
- Under a reviewed comparison plan, collect training and validation histories over sufficient epochs to assess learning behavior. Compare settings within training folds and use validation data for permitted operating-point selection; preserve the held-out test from tuning. No setting is selected by this draft.
- Evaluate supported full-input and restricted-input conditions on common cases, reporting file-level average precision, secondary ROC-AUC/window measures where defined, and complete abstention/coverage accounting. Freeze applicable choices before final test evaluation. If capture independence remains unverified, retain the source-file benchmark limitation.

## 6 Conclusion

This project seeks to understand intrusion detection under vendor-restricted O-RAN telemetry visibility, with reliability and abstention as supporting concerns. The work to date has established an auditable radio-data cohort, reproducible file-group partitions and report windows, and an executable GRU training demonstration. One epoch produced a mean training binary cross entropy of 0.571901 and a reloadable checkpoint. These results demonstrate pipeline feasibility, but do not yet establish generalization, useful detection under restricted visibility or an effective abstention policy.

The most significant current finding is methodological: source metadata uncertainty affects which reports support temporal analysis. A second caution is that the strong pooled relationship between uplink and downlink BLER varies substantially across files, so it does not justify automatic telemetry removal. No unexpected model-performance result can be established because held-out performance and multi-epoch learning histories have not been measured.

Future work should substantiate capability profiles, resolve or clearly bound capture independence, and integrate agreed model and quality inputs. Subsequent experiments should assess learning behavior, detection errors and coverage under justified restrictions. Production use would additionally require validated KPI semantics, observable quality metadata, deployment latency and failure testing, monitoring and an explicit response to unavailable inputs. Alternative architectures remain possible future comparisons; none is committed by this draft.

## References

dodo0-0. (2026). *AAI-590-Final-Team-Project-Group3* (Revision 0c8c9d3) [Computer software]. GitHub. https://github.com/dodo0-0/AAI-590-Final-Team-Project-Group3/tree/0c8c9d39bf653e12856337a44d297dd2b35c6f68
