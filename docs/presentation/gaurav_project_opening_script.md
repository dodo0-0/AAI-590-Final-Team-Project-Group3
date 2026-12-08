
## Slide 1  Intrusion detection with restricted O-RAN telemetry

About 15 seconds.

Hello everyone. I am Gaurav SS. I will introduce our AAI-590 project, explain the data and exploratory findings, and present the threat model, evaluation approach and policy for when the system should withhold a prediction.

## Slide 2  Our project question

About 35 seconds.

Our project asks how reliably intrusion detection can operate when an O-RAN implementation exposes only a restricted subset of telemetry, and when it should abstain. The motivation is that a decision depends on the measurements available to the detector.

We use recorded radio telemetry from NetsLab-5GORAN-IDD for an offline study. I will first explain the dataset and its evidence limitations, then show how those findings shape our evaluation and reliability rules.

## Slide 3  Source evidence determines the analysis cohort

About 35 seconds.

My contribution establishes which data supports our analysis and how we evaluate decisions. We audited 45,244 database reports. Matching source measurements and metadata support a primary cohort of 43,704 reports. We retain the other 1,540 separately because their source clocks and identity metadata are uncertain.

The chart shows scenario-label support in that primary cohort. These counts define our evidence base. They do not establish independent captures or detection performance.

## Slide 4  Pooled correlation hides file variation

About 35 seconds.

The dataset also limits what we can conclude about reducing telemetry. Downlink and uplink block-error rates have a strong pooled correlation, around 0.9755. But individual source files range from about 0.023 to 0.988, and two files have undefined correlation because an input is constant.

That variation means a pooled relationship cannot justify automatically dropping a measurement. It also tells us nothing about which metrics a particular vendor actually exposes.

## Slide 5  Evaluation boundary and telemetry visibility

About 35 seconds.

Our analytical boundary begins with recorded radio telemetry. We track the records through audited windows, scores and final decisions. We study the labeled network-activity scenarios without assuming collector compromise, forged telemetry or an automated response.

The small patterns distinguish a measurement that an implementation never exposes from gaps in reports for a supported measurement. These are different conditions. No verified vendor capability profile exists yet, and provenance defects alone do not prove an attack.

## Slide 6  Keep related reports in the same partition

About 35 seconds.

The protocol keeps every source file together. The saved primary split has 24 training groups, eight validation groups and eight test groups. Training contains the three grouped cross-validation folds. Learned preprocessing must fit only the relevant training data, and test evaluation follows frozen choices.

Windows contain ten reports in source order, with partial tails retained. These are report-count windows. File separation does not prove capture independence, and two benign test groups cannot substantiate very low false-positive rates.

## Slide 7  Insufficient evidence leads to abstention

About 35 seconds.

The policy returns benign, attack or abstain. Completeness uses the lowest observed-valid fraction across required metrics, before imputation. We use each tail's actual expected length, so padding or filled values cannot make it look more complete.

Missing quality, an invalid score or an unsupported short input must remain explicit. Required metrics, producer contracts and numerical cutoffs are still pending. This is the documented policy definition, with a tested completeness helper, rather than a completed empirical policy evaluation.

## Slide 8  Count abstained attacks as unresolved

About 35 seconds.

Evaluation retains every cell in this table. An attack can be detected, missed or abstained, and benign cases can also receive any of the three outcomes. An abstained attack stays in the attack denominator and earns no detection credit.

We report coverage alongside full-population detection and unresolved attacks. A lower error rate among accepted cases could hide reduced attack coverage. Our accounting helper tests these definitions. The final detector and integrated policy still need measured outcomes, which the team will add after agreeing on integration responsibilities.
