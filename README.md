# Intrusion Detection with Vendor-Restricted O-RAN Telemetry

This project is part of **AAI-590** in the Applied Artificial Intelligence
program at the **University of San Diego**. Team: **Group 3**.

This is the **whole-team project repository and README** for Gaurav SS,
Nitendra Tiwari and Marco Gonzalez Ortiz. It covers the shared dataset work,
model training/calibration, telemetry-quality interface and evaluation. Final
code, notebook PDFs, report, slides and video are team deliverables; individual
contribution extracts are intermediate materials for integration.

**Project Status: Active.** Research and integration are in progress.
Documentation checked December 8, 2026; this is not a completed-system claim.

**Repository:** [AAI-590 Final Team Project Group 3](https://github.com/dodo0-0/AAI-590-Final-Team-Project-Group3)

## Installation

Use Python 3.11 or later. Run these commands from PowerShell:

```powershell
git clone https://github.com/dodo0-0/AAI-590-Final-Team-Project-Group3.git
cd AAI-590-Final-Team-Project-Group3
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Torch-dependent tests may skip until the training dependency is installed.
Raw data and results are distributed separately; cloning alone does not make
the notebooks or training pipeline executable. See [setup.md](setup.md) for
notebook/training dependencies, data restoration and execution steps. Preserve
local changes before synchronizing an existing checkout.

## Project Intro/Objective

The project investigates how reliably intrusion detection can operate when
O-RAN implementations expose only a restricted subset of radio telemetry,
and when the detector should withhold a prediction. The intended application
is security monitoring with explicit limits on what available measurements
can support. The study uses recorded NetsLab-5GORAN-IDD radio telemetry for
offline analysis; it does not claim live deployment or automated mitigation.

Vendor-restricted visibility is the primary question. A measurement never
exposed by an implementation differs from an intermittently missing or stale
report. Reliability and abstention support this question; shortcut checks
support evaluation validity. Report-degradation experiments are secondary
and require separate justification. See [research scope](docs/research_scope.md).

## Partners/Contributors

| Contributor | Assigned workstream |
| --- | --- |
| Gaurav SS | Threat model, evaluation protocol and abstention policy; supporting audits/EDA and project introduction |
| Nitendra Tiwari | Model development, training pipeline and calibration |
| Marco Gonzalez Ortiz | Telemetry interface and observable-quality masks; degradation/playback remains secondary under the scope clarification |

The three workstreams contribute to one team project. Final integration and
submission cover all members; the table attributes implementation ownership.
Interfaces remain proposals until the relevant members record agreement.
No external project partner is identified.

## Methods Used

- Descriptive statistics, data visualization and feature-association analysis.
- Read-only source/database reconciliation and timestamp-provenance checks.
- Threat modeling and leakage prevention through provisional source-file groups.
- Deep learning: custom PyTorch GRU and TCN classifiers; an order-free linear baseline.
- Training-only standardization, grouped cross-validation, temperature scaling
  and development-set discrimination/calibration metrics.
- Required-measurement completeness, availability/validity masks and
  BENIGN/ATTACK/ABSTAIN outcome accounting.

The final integrated abstention policy and vendor-restriction comparison are
not yet demonstrated. Synthetic tests are not measured detector results.

## Technologies

| Technology | Use |
| --- | --- |
| Python 3.11+ | Audit, evaluation and modeling components |
| SQLite / SQL | Read-only access to the radio database |
| Jupyter / IPython | Analysis notebooks and saved evidence |
| PyTorch | Custom models, optimization and checkpoints |
| pandas, NumPy, Matplotlib, seaborn | Original descriptive EDA and visualizations |
| pytest | Synthetic unit and integration checks |
| Git / GitHub | Source history and team collaboration |

Dependency lists are direct requirements, not complete environment locks.
Record resolved versions and hardware with each actual experiment.

## Project Description

### Dataset and analysis population

The dataset is **NetsLab-5GORAN-IDD**. See its
[publisher record](https://zenodo.org/records/18923275) and
[Kaggle source](https://www.kaggle.com/datasets/netslabdemo/netslab-5g-oran-idd).
This project uses the radio subset rather than network packet captures.

| Inspected local snapshot | Audit description |
| --- | --- |
| Selected files | Lower_Layer_Data.db and 49 source text files; 22,786,276 bytes total, excluding the extraction manifest |
| Database table | 45,244 reports and 25 stored columns, including identifiers and labels |
| Primary cohort | 43,704 reports with matching source measurements and metadata |
| Secondary cohort | 1,540 uncertain-clock reports retained for non-temporal diagnostics |
| Scenario categories | Benign, BruteForce, DDoS, DoS, Probe and Web attacks |
| Primary windows | 4,332 complete ten-report windows and 74 retained tails; 4,406 total |
| Primary group allocation | 24/8/8 training/validation/test source-file groups; seed 42; three grouped CV folds within training |

The initial model input set contains 13 radio measurements: `dlMcs`, `dlBler`,
`ulMcs`, `ulBler`, `phr`, `pcmax`, `rsrq`, `sinr`, `rsrp`, `rssi`, `cqi`,
`pucchSnr` and `puschSnr`. This is not a verified vendor capability profile.
Identifiers, labels, source references and timestamps remain audit metadata
rather than predictors. Byte counters remain excluded while their semantics
are unresolved.

Consult the [dataset inventory](docs/dataset_inventory.md),
[schema findings](docs/data_audit_findings.md) and
[cleaning/interpretation ledger](docs/eda_cleaning_addendum.md) for field
interpretation, cleaning decisions and unresolved units. Later findings
qualify the historical entries in these documents.

### Research question and planned comparison

The working hypothesis is that restricting required telemetry can reduce
detection effectiveness or the fraction of cases supporting a reliable
decision. A justified comparison must report detection, false positives,
coverage and unresolved attacks across reviewed availability profiles.
This hypothesis has not yet been established by a completed restriction study.

The [threat model](docs/threat_model.md),
[evaluation protocol](docs/evaluation_protocol.md) and
[abstention policy](docs/abstention_policy.md) define the analytical boundary.
EP-1 through EP-6 and AP-1 completeness are approved. Required model/quality
interfaces, numerical quality cutoffs and security constraints remain pending.

### Implemented work and remaining limits

| Area | Current evidence and limits |
| --- | --- |
| Data preparation and evaluation | Gaurav: saved audits/manifests, descriptive summaries, tested completeness and three-outcome accounting helpers; no integrated policy-performance claim |
| Models and calibration | Nitendra: GRU/TCN/linear code and tests merged through PR #1; documented CV/validation experiments need their external logs, predictions and checkpoints for independent verification |
| Telemetry-quality production | Marco: clean-grid producer and evidence documentation are on GitHub; structural-exposure handling is implemented, but capability profiles and AP-2 remain unagreed |
| Final experiment | Reviewed capability profiles, agreed interfaces and integrated full-denominator evaluation remain pending |

Latest remote contents inspected for this README were at
[`f403b68`](https://github.com/dodo0-0/AAI-590-Final-Team-Project-Group3/commit/f403b686ce1d1cd7c30c82613a4762d7269eea36).
See Nitendra's [handoff](https://github.com/dodo0-0/AAI-590-Final-Team-Project-Group3/blob/f403b686ce1d1cd7c30c82613a4762d7269eea36/docs/nitendra_handoff_and_validation_evidence.md),
the proposed [interface](https://github.com/dodo0-0/AAI-590-Final-Team-Project-Group3/blob/f403b686ce1d1cd7c30c82613a4762d7269eea36/docs/integration_interface_nitendra_marco.md)
and Marco's [mask-export evidence](https://github.com/dodo0-0/AAI-590-Final-Team-Project-Group3/blob/f403b686ce1d1cd7c30c82613a4762d7269eea36/docs/observable_masks_evidence.md).
Execution documentation is distinct from independent artifact verification.
The local preparation workspace may lag remote code.

The [verified merged-contribution inventory](docs/teammate_contribution_inventory.md)
confirms that both teammates' code and written evidence are already in the
shared repository. Nitendra's handoff contains model/results tables; Marco's
extract contains methodology/results prose. Use these for team report and
presentation integration; actual external results remain separate from summaries.

Known challenges include uncertain clock provenance, unverified capture
independence, only two benign validation and two benign test groups, and
limited attack-family support in a training fold. Windows count reports
rather than verified seconds. These limits preclude claims of low operational
false-positive rates, vendor-specific reliability or production readiness.
Scored-only diagnostics must not replace abstention-aware accounting of all
planned cases.

### Navigate the work

- Start with [notebooks/00_combined_dataset_audit.ipynb](notebooks/00_combined_dataset_audit.ipynb),
  combining provenance audits and descriptive follow-up.
- The original [EDA notebook](AAI590_Data_Cleaning_EDA.ipynb) is retained;
  its calendar-time plots do not override the approved raw-unit protocol.
- Use [setup.md](setup.md) for the whole-team execution environment and
  [team handoff](docs/team_handoff.md) for components, artifacts and deliverable integration.
- Use [planning/checklist.md](planning/checklist.md) as the task-status authority;
  [progress](docs/progress.md) and [decisions](docs/decisions.md) retain evidence.
- Follow the [code-submission checklist](docs/code_submission_checklist.md)
  for the whole team's final notebook PDFs, raw Python files and repository URL.
- Use the [exact final submission file list](docs/final_submission_file_list.md)
  for the two canonical notebook PDFs, 16 source modules and 14 relevant tests.

The final submission covers all three contributors. Historical weekly
assignment drafts and the Assignment 5.1 smoke demonstration are retained as
development history; they are not required final deliverables merely because
they are in the repository. Use the final GRU/TCN pipeline and mask producer
for the team implementation inventory, and include every final-project
notebook used by any member. The submission guide identifies the current
canonical notebooks and Python components.

Raw data, result bundles, credentials, environments, caches and bytecode
should remain outside Git. Input hashes identify the snapshot; an unavailable
Kaggle revision must not be invented.

## License

No software license has been selected. The team must agree before adding a
`LICENSE` file; this README does not assign one. The publisher's record lists
the dataset under [CC BY 4.0](https://zenodo.org/records/18923275); verify the
applicable terms for the exact data distribution used. Dataset terms are
separate from the code-license decision.

## Acknowledgments

We acknowledge the University of San Diego Applied Artificial Intelligence
program and the NetsLab-5GORAN-IDD dataset creators. Dataset attribution:

Abed Zadeh, F., Civciss, A., Wickrama Arachchilage, V. R., Liyanage, M., &
Sandeepa, C. (2025). *5G open radio access network multi-modal intrusion
detection dataset (NetsLab-5GORAN-IDD)* [Data set]. Zenodo.
https://zenodo.org/records/18923275
