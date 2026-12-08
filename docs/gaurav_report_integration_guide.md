# Integrating Gaurav's final report contribution

Updated December 7, 2026. This is a section extract for the single team
report, not an independent final report or evidence that all experiments are
complete. It covers Gaurav's threat modeling, evaluation protocol and
abstention-policy responsibilities, with the audit findings needed to explain
those choices. At Gaurav's request it now also includes Introduction and
Literature Review writing. It does not reassign Nitendra's or Marco's implementations.

## Files to use

- output/doc/AAI590_Report.docx: editable, template-based expanded contribution.
- output/pdf/AAI590_Gaurav_Report.pdf: visually checked six-page reading copy.
- docs/gaurav_expanded_report_contribution.md: editable prose source.

The earlier four-page contribution and its manuscript are retained unchanged
as historical versions. Use the expanded files for the next merge.

The expanded files were renamed locally after generation. Their SHA-256 values
match the previously verified expanded DOCX/PDF exactly; the shorter filenames
above are the current handoff names. This remains Gaurav's contribution extract,
not a completed team report despite the generic Word filename.

The original AAI590 Capstone Project Template (1).docx remains unchanged.
The Word extract retains its title/author layout, body columns, styles,
section geometry and native header/footer fields. Names only are included,
following Gaurav's earlier preference; no emails were invented.

## Where each block belongs

| Extract block | Merge destination | Action |
| --- | --- | --- |
| Title and member names | Team front matter | Use once across the team; do not paste a second title block. The contribution subtitle can be removed when merging. |
| 1 Introduction | Team Section 1 | Keep the visibility question and explicit pending experiments. |
| 2 Data Summary | Team Section 2 | Merge provenance, cohort and feature-interpretation paragraphs with the existing EDA discussion; remove repetition. |
| 3 Literature Review | Team Section 3 | Retain existing-work attribution and qualifications; final-model context needs Nitendra's review. |
| 4.1 Threat model | Team Section 4 Methodology | Keep the offline observation boundary, attacker limits and visibility-versus-report-loss distinction. |
| 4.2 Cohorts and leakage controls | Team Section 4 Methodology | Keep the actual saved groups/windows; cross-reference the final model's input handling when supplied. |
| 4.3 Scoring and evaluation | Team Section 4 Methodology | Keep approved definitions; add the final model/calibration procedure from Nitendra separately. Renumber subsections after merging. |
| 4.4 Abstention and accounting | Team Section 4 Methodology | Retain approved definitions and honest pending-parameter status. Update only after actual agreements and validation evidence. |
| 5 Results | Team Section 5 | Merge the methodological findings and component verification with actual model/playback results; do not treat synthetic tests as detector performance. |
| 6 Conclusion | Team Section 6 | Use as the methodological contribution to the shared conclusion, not a replacement for the team's overall result summary. |
| References | One team reference list | Deduplicate dataset/repository entries and retain alphabetical APA 7 formatting and accessible URLs. |

Use Word's destination styles when pasting into the same supplied template.
Do not paste section-break characters or duplicate headers/footers. Keep
the three main paragraphs/styles and their emphasis; review the final layout
after all contributors' text is merged. Sections 1 and 3 are now included by
request; no abstract or final model implementation has been added. Sections
4-6 remain a methodological contribution, rather than a complete team account.

## What this contribution establishes

The bounded threat model and EP-1 through EP-6 are documented and reviewed.
The fixed cohort/window/split references exist. AP-1 completeness is defined
and implemented, and abstention-aware accounting is implemented. The report
describes those facts and their limitations. It does not claim that the full
abstention policy or final comparative evaluation has been executed.

The Assignment 4.1 literature draft and Assignment 5.1 GRU demonstration are
submission-support work, not additions to Gaurav's assigned responsibilities.
The GRU smoke-test loss, architecture and checkpoint are deliberately absent
from this contribution. Nitendra can decide whether the team later uses that
scaffolding; it is not presented as the final model.

## Team-dependent items before final submission

| Pending item | Required contribution or agreement | Report consequence |
| --- | --- | --- |
| Final model, learned processing, scores and calibration | Nitendra's implementation and evidence | Add architecture, training/optimization procedure, learning histories and supported evaluation results. |
| Restriction/degradation conditions and alignment | Source-backed capability evidence plus team-approved comparison; Marco supplies his agreed telemetry/degradation/playback work | Distinguish structural KPI unavailability from secondary report loss/staleness. Hypothetical profiles must be labeled. |
| Policy inputs and numerical parameters | Agree required KPIs, validity masks, expected-grid observability, score semantics, tail support, security constraints and validation selection | Pending values cannot be replaced with invented defaults or retrospectively approved by report prose. |
| Final integrated experiments | Team agreement on execution and reporting ownership | Freeze relevant choices before final test; retain all cases and report coverage and unresolved attacks. |
| Final scientific conclusion | Supported measured results and team review | Do not claim reliable vendor-restricted detection, mitigation or deployment readiness from infrastructure tests. |

These rows identify dependencies, not a new assignment of all integration work
to Gaurav. Ownership changes require an explicit team agreement. New results
or interfaces should be checked against the protocol before replacing the
pending statements in the report.

## Page limit and review

The contribution is 2,543 words and renders to six pages in native Word,
including its title/author block and references. The final team report for
three members has a 20-page limit including figures,
tables and references; appendices are excluded. This extract reserves space
for the other contributions by using compact prose and no optional appendices.
Its standalone page count includes front matter and its own reference list;
merged length will differ after deduplication and integration.

Count pages in the assembled report, not by adding separate draft PDF lengths.
Keep essential results and limitations in the main text rather than moving
them into appendices to avoid the limit. The page limit alone does not make
the incomplete empirical study ready for final submission.

Next action: review this contribution, share the editable Word file with the
team, and merge it with Nitendra's and Marco's actual contributions. No upload,
teammate message, repository push or assignment submission was performed.

## Rebuild and verification

```powershell
.\.venv\Scripts\python.exe scripts/build_gaurav_report_contribution.py --source docs/gaurav_expanded_report_contribution.md --output output/doc/AAI590_Report.docx --qa results/expanded_report_contribution_2026-12-07 --record-date 2026-12-07
.\scripts\render_report_word.ps1 -InputDocx '.\output\doc\AAI590_Report.docx' -OutputPdf '.\output\pdf\AAI590_Gaurav_Report.pdf'
```

The Word renderer opens the DOCX read-only in a hidden native Word instance,
exports PDF and closes without saving the source. No bundled document runtime
or LibreOffice is exposed in this Windows session, so standard-library OOXML
patching and native Word export were used rather than an unverified DOCX/PDF
pair. The template and 25 preserve-only package parts are checked bytewise;
all three section geometries and original header/footer relationships remain.
All nine references have native clickable hyperlinks. Local validation records
are in results/expanded_report_contribution_2026-12-07/ and are not report references.
