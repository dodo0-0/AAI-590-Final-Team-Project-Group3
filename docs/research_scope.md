# Research scope confirmed by Gaurav

**Primary objective confirmed 2026-11-17; D022.** This page states the current
research framing. The [checklist](../planning/checklist.md) remains the single
task-status source. Earlier notes and titles are historical, not evidence
that the team approved replacing the vendor-visibility problem.

## Primary question

**How reliably can intrusion detection operate when O-RAN vendor
implementations expose only a restricted subset of telemetry, and when
should it abstain?**

Working title for alignment, subject to team/instructor review:
**Intrusion Detection with Vendor-Restricted O-RAN Telemetry**.
Working subtitle: **Reliability and Abstention under Limited Measurement
Visibility**. These describe a research question, not a demonstrated result.

## Meaning of the restriction

A vendor capability restriction concerns which measurements an implementation
exposes. It differs from loss, delay or staleness of reports for supported
measurements. A dataset clock/provenance defect is a separate evidence issue;
it does not demonstrate a vendor restriction or malicious telemetry failure.

Dataset column presence does not establish availability through a particular
vendor, software version, interface or service-model implementation. No such
capability map or experimentally justified restriction profile has yet been
established in this workspace. The archive is an offline measurement source,
not a verified deployment or interoperability test.

Each eventual restriction profile needs traceable support: implementation and
version, observation/interface context, available versus unavailable metrics,
source location, and limitations. If only a hypothetical restriction can be
supported, label it synthetic/illustrative. Never label an arbitrary removed
feature group as a real vendor profile. Neither standards support nor the
existence of an interface automatically establishes implemented capability.

## Role of existing work

| Work | Role in the confirmed scope |
| --- | --- |
| Data/source/timing audits | Determine which observations and claims are defensible; preserve provenance limitations |
| Cohort, windows and fixed grouped splits | Shared reproducible evaluation foundation; not vendor-capability evidence |
| Shortcut checks | Supporting evaluation-validity checks, not the headline research problem |
| Required KPI and model contracts | Establish whether a model/policy can operate with a documented available subset |
| Abstention and full outcome accounting | Assess when restricted evidence is insufficient without hiding missed attacks |
| Dropped/stale/less-frequent reports | Secondary conditions requiring separate justification and scenario agreement |

EP-1 through EP-6 and AP-1 remain the accepted foundations. No raw data,
cohort membership, window definition, partitions, metric denominator or
numerical threshold is changed by this scope clarification. Those approvals
did not approve vendor profiles or a completed restriction experiment plan.

AP-1 measures observed-valid completeness over an agreed required KPI set.
It does not, by itself, measure whether that set contains sufficient security
evidence. Do not silently remove an unavailable required KPI to manufacture
perfect completeness. An agreed reduced-input model and its required set,
or abstention when required inputs are unavailable, must be explicit. The
choice and comparison rules remain part of the pending protocol extension.

## What must be agreed before restriction experiments

1. Establish a source-backed capability/measurement inventory, distinguishing
   known unavailability from unverified availability.
2. Propose feasible profiles and a common evaluation population/grid. Explain
   what can be represented by the dataset and what cannot.
3. With Nitendra, agree the model/required-input handling under each profile,
   including whether a reduced-input model is a distinct fitted condition.
   Do not claim a missing feature is recoverable through imputation alone.
4. With Marco, agree representation of structural unavailability versus report
   failure. This is a handoff proposal, not an assigned implementation/API.
5. Gaurav reviews the restriction comparison, validity checks, policy objectives
   and constraints before fitting/selecting/testing those conditions.

No vendor choice, profile, minimum telemetry set, retraining strategy, quality
cutoff or security budget is adopted here. A negative finding or an inability
to substantiate vendor-specific claims is a reportable limitation.

## Ownership and next task

Gaurav owns threat modeling, evaluation protocol, abstention and interpretation.
Nitendra retains models/calibration; Marco retains degradation/playback.
This clarification transfers no implementation ownership and adds no telemetry
acquisition framework, eBPF agent, simulator or production integration.

The next task is CAP-01: prepare the evidence inventory for telemetry
availability and identify what remains unknown. CAP-02 will review restriction
profiles and the comparison protocol. Supporting shortcut work and secondary
degradation scenarios must not displace that primary path.
