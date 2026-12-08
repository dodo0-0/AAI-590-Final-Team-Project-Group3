# Intrusion Detection with Vendor-Restricted O-RAN Telemetry

Gaurav's Contribution Extract with Introduction and Literature Review

Gaurav SS | Marco Gonzalez Ortiz | Nitendra Tiwari

## 1 Introduction

Intrusion detection in an Open Radio Access Network (O-RAN) depends on the measurements available to it. O-RAN supports programmable control and monitoring (Polese et al., 2023), but an application's required telemetry may not be supported by a particular implementation (Wen et al., 2026). Reliability with rich measurements does not establish reliability with restricted visibility.

The project's primary question is: how reliably can intrusion detection operate when O-RAN vendor implementations expose only a restricted subset of telemetry, and when should it abstain? The intended comparison concerns explicitly justified measurement-availability profiles. Intermittent missing reports and stale observations are different conditions and require separate justification. A vendor's unsupported measurement cannot be treated as a briefly missing value or reconstructed as if it had been observed.

The study uses radio telemetry from NetsLab-5GORAN-IDD (Abed Zadeh et al., 2025). This contribution establishes dataset accounting, a bounded threat model, evaluation definitions and abstention rules. Vendor-specific conclusions and detector effectiveness remain dependent on agreed profiles, model outputs and integrated experiments.

## 2 Data Summary

The study uses the radio-telemetry portion of NetsLab-5GORAN-IDD (Abed Zadeh et al., 2025). The inspected local snapshot contains 45,244 database reports and 49 source files. Source/database reconciliation identified 43,704 reports with unique matching radio measurements and source metadata. These reports form the primary sequence-analysis cohort. The remaining 1,540 reports have radio-measurement matches without the corresponding source clocks and identity metadata; they are retained separately for non-temporal diagnostics. The original files are preserved and identified by cryptographic hashes rather than an unavailable Kaggle revision number. A correspondence match does not authenticate the original clock, labels or independent capture identity.

The primary cohort contains benign, brute-force, distributed denial-of-service, denial-of-service, probe and web-attack scenario labels. It excludes the current 648 DoS ACK and 892 DoS SYN database reports from temporal analysis. Consequently, the presence of all six broad categories does not establish coverage of every attack mechanism. Labels describe recorded scenarios rather than verified exploitation of each observed user device. Identifiers, label fields, source references and raw timestamp values remain audit metadata rather than model predictors.

Downlink and uplink block-error rates had a primary-cohort pooled correlation of approximately 0.9755, but the 38 files with defined correlations ranged from approximately 0.0230 to 0.9884. Two files had constant inputs. This variation does not justify removing either measurement. Unresolved counter semantics and clock units also preclude byte-rate conversions and physical-time quality cutoffs. Reproducible audit documentation is available in the project repository (dodo0-0, 2026).

## 3 Literature Review

### 3.1 O-RAN visibility and cross-layer detection

Polese et al. (2023) connect O-RAN's disaggregated components and open interfaces with data-driven monitoring and security challenges. Architectural openness alone does not establish that every implementation exposes every required measurement.

Wen et al. (2026) address this visibility constraint through TELERAN, a preliminary telemetry-acquisition system. It combines an extended Berkeley Packet Filter (eBPF) kernel filter with user-space protocol parsing and demonstrates integration with OpenAirInterface and srsRAN without modifying their source code. This work investigates obtaining additional visibility. Its acquisition mechanism does not establish the reliability of a detector operating with a restricted measurement set. The distinction motivates evaluating what decisions remain supported when additional telemetry cannot be obtained.

Fard et al. (2026) directly study cross-layer intrusion detection using radio telemetry, network-flow records and their fusion across seven architectures and ten run-disjoint seeds. Radio features matched or exceeded flow features on the reported ROC-AUC and run-level detection measures. Fusion improved detection at the selected one-percent false-positive operating point only for GRU and Transformer, while DoS-to-benign confusion persisted across the tested configurations. These findings show that additional modalities do not consistently improve operating-point performance. They concern the tested dataset and windowed representations, rather than proving that radio measurements are universally sufficient or that particular vendor restrictions are harmless.

### 3.2 Sequence models for intrusion detection

Cho et al. (2014) introduced the gated recurrent unit (GRU) within a translation encoder-decoder. Its gates control retention and updating of a hidden representation across sequence positions. The original language experiments do not establish suitability for O-RAN security.

Cao et al. (2022) provide application evidence through a network intrusion classifier combining convolutional feature extraction and a GRU, evaluated on NSL-KDD, UNSW-NB15 and CIC-IDS2017. Their pipeline also uses sampling, feature selection and attention, so its results cannot be attributed to a GRU alone. Together with the GRU configurations examined by Fard et al. (2026), this supports investigating sequence architectures without importing another study's accuracy or claiming that an architecture resolves restricted visibility. This literature discussion does not select the team's final model or training configuration.

### 3.3 Evaluation validity and selective prediction

Pendlebury et al. (2019) developed TESSERACT to investigate spatial and temporal bias in Android malware classification. Their findings show how evaluation distributions and time relationships can distort apparent effectiveness. This supports scrutiny of collection boundaries and splits, without establishing a shortcut in the present dataset or authenticating independent captures.

Geifman and El-Yaniv (2017) study selective classification, in which a classifier rejects some inputs to trade prediction coverage for error among accepted cases. Their experiments establish this distinction on image benchmarks, rather than an O-RAN quality threshold. Rejection based on unavailable required measurements is also different from rejection based on learned confidence. In security evaluation, reporting accepted-case performance alone leaves unanswered how many attacks received no decision. Coverage and abstained attacks therefore require explicit accounting alongside detection outcomes.

## 4 Methodology

### 4.1 Threat model and observation boundary

The protected interests are reliable operator security decisions and network-service availability. The analytical boundary follows extracted radio records through cohorts, windows, scores and outcomes. Upstream collection placement, deployed interfaces and authenticated event timing remain unverified. The study is an offline classification and reliability assessment, without an automated mitigation or live-deployment claim.

The bounded attacker model concerns network activity associated with the labeled scenarios. Attacker privileges, infrastructure access, device control and rates are unknown. An observed device is not necessarily the attacker. Collector compromise, forged telemetry, poisoning, adversarial model queries and active response are outside scope. Provenance inconsistencies do not prove malicious modification.

The primary research concern is structural telemetry visibility: which measurements an implementation exposes. This differs from missing, delayed or stale reports for an otherwise supported measurement. Dataset column presence does not verify implementation support. Vendor comparisons require documented implementation/version information and an agreed mapping between capabilities and model inputs. These profiles remain pending. Report-degradation conditions are secondary and require their own justification; they cannot establish vendor restrictions by themselves.

Validity risks include uncertain lineage, related captures across partitions, metadata shortcuts, preprocessing leakage and hidden missing evidence. Controls are cohort separation, whole-file grouping, fixed partitions, training-only fitting and full abstention accounting. They do not establish capture independence or causal attack effects.

### 4.2 Cohorts windows and leakage prevention

All streams and windows from a source file remain in one provisional split group; documented capture links require merging files. Without authenticated capture identifiers, performance analysis is a source-file benchmark. Exact-identity non-overlap and gap-based reconstructions do not prove independence.

The fixed allocation uses seed 42 and approximately 60/20/20 percent of primary file groups for training, validation and test: 24, eight and eight groups, respectively. Benign groups are distributed six, two and two. Three grouped cross-validation folds are confined to training. Binary class support is checked, but attack-family support is limited: one training-CV fitting fold lacks primary DoS examples. Two benign validation groups and two benign test groups cannot substantiate very low false-positive-rate guarantees.

Each primary window contains ten observed reports from one source and one observed cell/device/identity stream, in source order, with stride ten. Partial tails remain planned evaluation cases. This produces 4,332 complete windows and 74 tails, totaling 4,406 windows. The training, validation and test partitions contain 2,669, 838 and 899 windows. These are report-count windows, not verified ten-second intervals. Raw timestamp order is checked without conversion to calendar dates or physical-time rates. No window crosses a source boundary, and unsupported short inputs are not silently deleted.

Model selection is specified within the training folds, with preprocessing and feature selection refitted on each fitting fold. Validation is reserved for calibration and operating-policy selection. Learned transforms must not use validation or test distributions. Global schema and provenance audits are disclosed, so the test population is performance-held-out rather than previously unseen at the integrity-inspection level. Final test evaluation requires frozen models, inputs, thresholds and comparison conditions. The model architecture and fitted artifacts remain separate model-development contributions.

### 4.3 Scoring and evaluation protocol

The task is binary: benign versus any supported attack scenario. The protocol specifies attack-score direction, consistent window identifiers and one assessment per source file until capture identities are verified. For report-scoring baselines, window scores are the mean report score; an assessment score is the maximum available window score. A model that directly scores windows must supply its score semantics through an agreed interface. Score availability is always reported, and absent scores are not replaced with benign values.

The primary ranking measure is file-level average precision, with ROC-AUC and window-level summaries as secondary measures. Average precision and trapezoidal precision-recall area are not interchangeable. Metrics without the required class or denominator support remain unavailable with an explicit reason. Pooled window summaries are labeled because long files contribute more observations. Source groups, seeds and repeated degradations are not treated as interchangeable independent replicates.

The approved validation-only threshold objective gives equal weight to the fractions of all attack and all benign assessments correctly classified. In symbols, U = 0.5(TP/N_A + TN/N_B), where N_A and N_B include abstentions and unscorable cases. Abstentions earn neither true-positive nor true-negative credit. Candidate score boundaries include the all-attack and all-benign cases; equality predicts attack, and utility ties select the higher threshold. Numerical operating thresholds have not been selected. Quality constraints and their selection rules remain pending rather than being inferred from a convenient validation result.

At the file level, any accepted attack window yields ATTACK. BENIGN requires at least one planned window and every planned window to be accepted benign. Otherwise the outcome is ABSTAIN. This prevents a partially observed file from being certified benign merely because its available windows look normal. Ranking scores and quality-gated decisions serve different purposes and must be reported separately.

### 4.4 Abstention and security accounting

The baseline policy distinguishes BENIGN, ATTACK and ABSTAIN. Abstention means insufficient supported evidence; it is neither successful detection nor an assumed operational response. The approved completeness measure is the minimum observed-valid fraction across the model's required KPIs. Each fraction counts distinct valid observations before imputation against the expected positions in that window. Full windows use ten positions; a retained tail uses its actual expected length. Padding, imputed values, duplicates and observations outside the grid cannot increase completeness. Unknown quality metadata remain unknown rather than being assigned perfect quality.

A configured policy abstains for no usable observations, unsupported short input, missing or invalid score, unavailable required quality, or completeness below its frozen cutoff. Equality at the completeness cutoff passes; accepted scores at or above the classifier threshold yield ATTACK. High attack scores do not bypass the quality requirement. A fully observed tail can have complete measurements yet remain unsupported by a particular model. Structural absence of a required KPI cannot be hidden by silently shrinking the required set. Model compatibility or an explicitly agreed reduced-input alternative is necessary.

The required KPI set, validity rules, observable masks, score contract, short-input support, numerical quality cutoff and security/coverage constraints remain unresolved. An incomplete experiment configuration must stop validation rather than produce a misleading all-abstain result. Clean reference windows support offline accounting, but using their expected counts operationally requires an observable schedule or equivalent contract. Hidden clean values, future reports, test labels and degradation-injection labels cannot become policy inputs.

Reporting retains all six cells of the benign/attack truth against the three outcomes: true positives, false negatives, abstained attacks, false positives, true negatives and abstained benign cases. Coverage and retained error are reported alongside full-population attack detection, false-positive behavior and class-specific abstention. Missed or unresolved attacks include false negatives and abstained attacks, with the two counts shown separately. A reduction in retained error accompanied by increased attack abstention is not automatically a security improvement. The documented definitions and pending interfaces are versioned in the repository (dodo0-0, 2026).

## 5 Results

The completed methodological work produced reproducible cohort, group, window and split manifests without changing the raw telemetry. All 45,244 database reports remain accounted for, including the 1,540 reports outside primary temporal analysis. The 43,704-report primary cohort is represented by 4,406 windows with retained tails. These findings establish the population and accounting structure for evaluation; they do not measure intrusion-detection effectiveness.

Two supporting components are implemented: required-KPI completeness and abstention-aware outcome accounting. Their synthetic tests exercise minimum completeness, tail denominators, known missing versus unknown metadata, invalid masks, undefined ratios and abstained attacks receiving no detection credit. The completeness implementation's recorded validation includes 24 new test cases; the outcome-accounting implementation includes 13 new cases. These are software checks rather than empirical policy results. Integrated score ingestion, quality-gated decisions, threshold selection and vendor-restriction evaluation remain pending. No detection, calibration or abstention-performance claim follows from these components alone.

## 6 Conclusion

The contribution establishes a bounded threat model, a leakage-conscious evaluation protocol and an explicit abstention definition for intrusion detection under restricted O-RAN telemetry visibility. Its main methodological finding is that source-metadata uncertainty changes defensible temporal coverage, while file grouping remains a provisional substitute for authenticated capture identity. The remaining research conclusions depend on source-backed capability profiles, agreed model/quality interfaces and measured full-denominator outcomes. Until those experiments are completed, the framework supports reproducible evaluation without establishing reliable detection under a particular vendor restriction or readiness for deployment.

## References

Abed Zadeh, F., Civciss, A., Wickrama Arachchilage, V. R., Liyanage, M., & Sandeepa, C. (2025). *5G open radio access network multi-modal intrusion detection dataset (NetsLab-5GORAN-IDD)* [Data set]. Zenodo. https://zenodo.org/records/18923275

Cao, B., Li, C., Song, Y., Qin, Y., & Chen, C. (2022). Network intrusion detection model based on CNN and GRU. *Applied Sciences, 12*(9), Article 4184. https://doi.org/10.3390/app12094184

Cho, K., van Merriënboer, B., Gulcehre, C., Bahdanau, D., Bougares, F., Schwenk, H., & Bengio, Y. (2014). Learning phrase representations using RNN encoder-decoder for statistical machine translation. In *Proceedings of the 2014 Conference on Empirical Methods in Natural Language Processing (EMNLP)* (pp. 1724-1734). Association for Computational Linguistics. https://doi.org/10.3115/v1/D14-1179

dodo0-0. (2026). *AAI-590-Final-Team-Project-Group3* (Revision 0c8c9d3) [Computer software]. GitHub. https://github.com/dodo0-0/AAI-590-Final-Team-Project-Group3/tree/0c8c9d39bf653e12856337a44d297dd2b35c6f68

Fard, H., Komarov, I., & Wunder, G. (2026). *Cross-layer intrusion detection in 5G O-RAN: Gains and limits of fusing radio telemetry with network flow records* [Preprint]. arXiv. https://doi.org/10.48550/arXiv.2606.22450

Geifman, Y., & El-Yaniv, R. (2017). *Selective classification for deep neural networks* [Preprint]. arXiv. https://doi.org/10.48550/arXiv.1705.08500

Pendlebury, F., Pierazzi, F., Jordaney, R., Kinder, J., & Cavallaro, L. (2019). TESSERACT: Eliminating experimental bias in malware classification across space and time. In *28th USENIX Security Symposium (USENIX Security 19)* (pp. 729-746). USENIX Association. https://www.usenix.org/conference/usenixsecurity19/presentation/pendlebury

Polese, M., Bonati, L., D'Oro, S., Basagni, S., & Melodia, T. (2023). Understanding O-RAN: Architecture, interfaces, algorithms, security, and research challenges. *IEEE Communications Surveys & Tutorials, 25*(2), 1376-1411. https://doi.org/10.1109/COMST.2023.3239220

Wen, H., Yegneswaran, V., Porras, P., Gehani, A., Sharma, P., & Lin, Z. (2026). Towards bridging the telemetry gap for security applications in 6G OpenRANs via eBPF. In *Workshop on Security and Privacy of Next-Generation Networks (FutureG) 2026*. https://doi.org/10.14722/futureg.2026.23040
