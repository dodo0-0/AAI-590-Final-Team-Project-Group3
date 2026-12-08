# Gaurav presentation script

Contribution only: threat modeling, evaluation protocol and abstention policy, with supporting audit/EDA. This file contains no teammate sections or proposed speaking assignments.

Slides 2-7 contain six narration segments of about 35 seconds each, totaling approximately 3:30. The cover can receive a brief introduction; the references are backup. Rehearse your actual duration. The team will decide the complete presentation structure and timing after adding their own work.

## Cover

I will cover the threat model, evaluation protocol and abstention policy, with supporting data-evidence checks.

## Slide 2  Source evidence determines the analysis cohort

About 35 seconds.

My contribution establishes which data support our analysis and how we evaluate decisions. We audited 45,244 database reports. Matching source measurements and metadata support a primary cohort of 43,704 reports. We retain the other 1,540 separately because their source clocks and identity metadata are uncertain.

The chart shows scenario-label support in that primary cohort. These counts define our evidence base. They do not establish independent captures or detection performance.

## Slide 3  Pooled correlation hides file variation

About 35 seconds.

The dataset also limits what we can conclude about reducing telemetry. Downlink and uplink block-error rates have a strong pooled correlation, around 0.9755. But individual source files range from about 0.023 to 0.988, and two files have undefined correlation because an input is constant.

That variation means a pooled relationship cannot justify automatically dropping a measurement. It also tells us nothing about which metrics a particular vendor actually exposes.

## Slide 4  Evaluation boundary and telemetry visibility

About 35 seconds.

Our analytical boundary begins with recorded radio telemetry. We track the records through audited windows, scores and final decisions. We study the labeled network-activity scenarios without assuming collector compromise, forged telemetry or an automated response.

The small patterns distinguish a measurement that an implementation never exposes from gaps in reports for a supported measurement. These are different conditions. No verified vendor capability profile exists yet, and provenance defects alone do not prove an attack.

## Slide 5  Keep related reports in the same partition

About 35 seconds.

The protocol keeps every source file together. The saved primary split has 24 training groups, eight validation groups and eight test groups. Training contains the three grouped cross-validation folds. Learned preprocessing must fit only the relevant training data, and test evaluation follows frozen choices.

Windows contain ten reports in source order, with partial tails retained. These are report-count windows. File separation does not prove capture independence, and two benign test groups cannot substantiate very low false-positive rates.

## Slide 6  Insufficient evidence leads to abstention

About 35 seconds.

The policy returns benign, attack or abstain. Completeness uses the lowest observed-valid fraction across required metrics, before imputation. We use each tail's actual expected length, so padding or filled values cannot make it look more complete.

Missing quality, an invalid score or an unsupported short input must remain explicit. Required metrics, producer contracts and numerical cutoffs are still pending. This is the documented policy definition, with a tested completeness helper, rather than a completed empirical policy evaluation.

## Slide 7  Count abstained attacks as unresolved

About 35 seconds.

Evaluation retains every cell in this table. An attack can be detected, missed or abstained, and benign cases can also receive any of the three outcomes. An abstained attack stays in the attack denominator and earns no detection credit.

We report coverage alongside full-population detection and unresolved attacks. A lower error rate among accepted cases could hide reduced attack coverage. Our accounting helper tests these definitions. The final detector and integrated policy still need measured outcomes, which the team will add after agreeing on integration responsibilities.

## Sharing with the team

Share the contribution-only PowerPoint. Teammates can add their own sections to the shared team presentation. This deck does not allocate or describe their unfinished work. Preserve the nine existing visualizations and source notes when integrating.

The final team video must include at least two minutes from each person and fit the applicable overall duration. Those are requirements for the assembled team presentation, not a reason to expand this contribution.

Assignment 4.1 and Assignment 5.1 submission drafts do not change project ownership. This contribution contains no GRU training result, calibration result or playback implementation. Required inputs, numerical cutoffs and empirical policy results remain pending.

## Sources

- https://zenodo.org/records/18923275
- https://github.com/dodo0-0/AAI-590-Final-Team-Project-Group3/tree/0c8c9d39bf653e12856337a44d297dd2b35c6f68
