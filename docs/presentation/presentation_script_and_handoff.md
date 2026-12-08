# Presentation script and team handoff

Gaurav's contribution is ready for review. Marco and Nitendra must replace their marked slides and add their narration before recording. This is not a completed team presentation.

Target: 9 minutes. The brief contains both an under-10-minute instruction and an 8-12-minute team range; 9 minutes satisfies both. Actual duration must be checked in rehearsal.

## Proposed speaking allocation

| Slides | Speaker | Target |
| --- | --- | --- |
| 1-3 | Marco Gonzalez Ortiz | 2:45 |
| 4-9 | Gaurav SS | 3:30 |
| 10-13 | Nitendra Tiwari | 2:45 |
| 14 | References, unspoken backup | 0:00 |

These are proposed presentation speaking roles, not changes to implementation ownership. Each speaker's target exceeds two minutes. Keep the final video between eight minutes and less than ten minutes.

## Gaurav speaking script

### Slide 4  Source evidence determines the analysis cohort

Target 2:45-3:20. About 35 seconds including pointing and transitions.

My contribution establishes which data support our analysis and how we evaluate decisions. We audited 45,244 database reports. Matching source measurements and metadata support a primary cohort of 43,704 reports. We retain the other 1,540 separately because their source clocks and identity metadata are uncertain.

The chart shows scenario-label support in that primary cohort. These counts define our evidence base. They do not establish independent captures or detection performance.

### Slide 5  Pooled correlation hides file variation

Target 3:20-3:55. About 35 seconds including pointing and transitions.

The dataset also limits what we can conclude about reducing telemetry. Downlink and uplink block-error rates have a strong pooled correlation, around 0.9755. But individual source files range from about 0.023 to 0.988, and two files have undefined correlation because an input is constant.

That variation means a pooled relationship cannot justify automatically dropping a measurement. It also tells us nothing about which metrics a particular vendor actually exposes.

### Slide 6  Define the boundary before making security claims

Target 3:55-4:30. About 35 seconds including pointing and transitions.

Our analytical boundary begins with recorded radio telemetry. We track the records through audited windows, scores and final decisions. We study the labeled network-activity scenarios without assuming collector compromise, forged telemetry or an automated response.

The small patterns distinguish a measurement that an implementation never exposes from gaps in reports for a supported measurement. These are different conditions. No verified vendor capability profile exists yet, and provenance defects alone do not prove an attack.

### Slide 7  Keep related reports in the same partition

Target 4:30-5:05. About 35 seconds including pointing and transitions.

The protocol keeps every source file together. The saved primary split has 24 training groups, eight validation groups and eight test groups. Training contains the three grouped cross-validation folds. Learned preprocessing must fit only the relevant training data, and test evaluation follows frozen choices.

Windows contain ten reports in source order, with partial tails retained. These are report-count windows. File separation does not prove capture independence, and two benign test groups cannot substantiate very low false-positive rates.

### Slide 8  Insufficient evidence leads to abstention

Target 5:05-5:40. About 35 seconds including pointing and transitions.

The policy returns benign, attack or abstain. Completeness uses the lowest observed-valid fraction across required metrics, before imputation. We use each tail's actual expected length, so padding or filled values cannot make it look more complete.

Missing quality, an invalid score or an unsupported short input must remain explicit. Required metrics, producer contracts and numerical cutoffs are still pending. This is the documented policy definition, with a tested completeness helper, rather than a completed empirical policy evaluation.

### Slide 9  Count abstained attacks as unresolved

Target 5:40-6:15. About 35 seconds including pointing and transitions.

Evaluation retains every cell in this table. An attack can be detected, missed or abstained, and benign cases can also receive any of the three outcomes. An abstained attack stays in the attack denominator and earns no detection credit.

We report coverage alongside full-population detection and unresolved attacks. A lower error rate among accepted cases could hide reduced attack coverage. Our accounting helper tests these definitions. The final detector and integrated policy still need measured outcomes, which my teammates will add.

## Before the team records

Replace slides 2-3 and 10-13 with the teammates' actual work. The existing cover and the six completed Gaurav slides can remain. Model architecture, training, empirical results and input/output or throughput demonstration are team additions, not fabricated placeholders with numbers.

Recheck the nine-visual inventory after editing. These are content exhibits, not logos or decoration. Preserve source citations in native speaker notes and add references for new model and playback content.

Rehearse and measure each speaker's actual time. The proposed schedule is not evidence that the recording meets the timing requirement. The final script will change when the teammates add their sections.

The Assignment 4.1 and 5.1 submission drafts do not change Gaurav's project responsibilities. No model score, training result or throughput measurement is added by this presentation task.

Gaurav script word count: 447. At roughly 125-135 spoken words per minute, allow time for pointing at the visuals within the 3:30 allocation.

## Sources

- https://zenodo.org/records/18923275
- https://github.com/dodo0-0/AAI-590-Final-Team-Project-Group3/tree/0c8c9d39bf653e12856337a44d297dd2b35c6f68
