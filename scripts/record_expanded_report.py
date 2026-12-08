"""Record the completed document checks; retain research draft review gates."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
guide = ROOT/'docs/gaurav_report_integration_guide.md'
text = guide.read_text(encoding='utf-8')
replacements = {
    'Prepared December 4, 2026.': 'Updated December 7, 2026.',
    'those choices. It does not reassign': 'those choices. At Gaurav\'s request it now also includes Introduction and\nLiterature Review writing. It does not reassign',
    'output/doc/AAI590_Gaurav_Report_Contribution.docx': 'output/doc/AAI590_Gaurav_Expanded_Report_Contribution.docx',
    'output/pdf/AAI590_Gaurav_Report_Contribution.pdf': 'output/pdf/AAI590_Gaurav_Expanded_Report_Contribution.pdf',
    'docs/gaurav_final_report_contribution.md': 'docs/gaurav_expanded_report_contribution.md',
    'after all contributors\' text is merged. No Sections 1 or 3, abstract or model\narchitecture were fabricated to make this extract look like the whole report.':
    'after all contributors\' text is merged. Sections 1 and 3 are now included by\nrequest; no abstract or final model implementation has been added. Sections\n4-6 remain a methodological contribution, rather than a complete team account.',
    '1,673 words and renders to four pages': '2,543 words and renders to six pages',
    '.\\.venv\\Scripts\\python.exe scripts/build_gaurav_report_contribution.py':
    '.\\.venv\\Scripts\\python.exe scripts/build_gaurav_report_contribution.py --source docs/gaurav_expanded_report_contribution.md --output output/doc/AAI590_Gaurav_Expanded_Report_Contribution.docx --qa results/expanded_report_contribution_2026-12-07 --record-date 2026-12-07',
    'Both references are native clickable hyperlinks. Local validation records\nare in results/final_report_contribution_2026-12-04/':
    'All nine references have native clickable hyperlinks. Local validation records\nare in results/expanded_report_contribution_2026-12-07/',
}
for before, after in replacements.items():
    assert before in text, before
    text = text.replace(before,after)
text = text.replace('The original AAI590',
    'The earlier four-page contribution and its manuscript are retained unchanged\nas historical versions. Use the expanded files for the next merge.\n\nThe original AAI590',1)
text = text.replace('| 2 Data Summary',
    '| 1 Introduction | Team Section 1 | Keep the visibility question and explicit pending experiments. |\n| 2 Data Summary',1)
text = text.replace('| 4.1 Threat model',
    '| 3 Literature Review | Team Section 3 | Retain existing-work attribution and qualifications; final-model context needs Nitendra\'s review. |\n| 4.1 Threat model',1)
guide.write_text(text,encoding='utf-8')

qa = ROOT/'results/expanded_report_contribution_2026-12-07'
record = json.loads((qa/'docx_validation.json').read_text(encoding='utf-8'))
assert record['pdf_pages'] == 6
record['visual_review'] = 'passed: all six final PNG pages inspected for layout, headings, glyphs, references and clipping'
record['existing_contribution_prose'] = 'Sections 2 and 4-6 preserved verbatim; original manuscript/DOCX/PDF retained'
record['research_status'] = 'draft; Gaurav review and teammate integration pending'
(qa/'docx_validation.json').write_text(json.dumps(record,indent=2),encoding='utf-8')

progress = '''

### 2026-12-07: Expanded contribution with Introduction and Literature Review

Gaurav authorized adding Sections 1 and 3 and checking the resulting length.
Created docs/gaurav_expanded_report_contribution.md and the corresponding
AAI590_Gaurav_Expanded_Report_Contribution.docx/PDF under output/doc and
output/pdf. Reused the existing contribution and Assignment 4.1 literature;
Sections 2 and 4-6 are preserved verbatim. The current document has 2,543
words, nine references and six native-Word pages including front matter and
references. Earlier four-page files remain unchanged. The integration guide
now points to the expanded version. D030 records the writing scope.

Executed .venv Python scripts/prepare_expanded_report.py, then
scripts/build_gaurav_report_contribution.py with --source, --output, --qa and
--record-date 2026-12-07 arguments documented in the guide. Rendered using
scripts/render_report_word.ps1 (native Word, read-only source). The first
seven-page render had two references on its last page; tightened only new
prose, rebuilt and rendered to six pages. Executed
scripts/check_expanded_report.py with PYTHONPATH=results/report_dependencies.
ZIP integrity, 25 preserved package parts, three retained section geometries,
existing-prose preservation, PDF text, names, headings and nine hyperlinks
passed. All six final page PNGs were visually inspected. Validation is in
results/expanded_report_contribution_2026-12-07/docx_validation.json.
Primary publication pages were checked for the selected added literature.
No pytest or model training was required or executed for this document change.

REPORT-01 remains in progress: document generation/verification is complete,
but user review and team merge are pending. No model, calibration, telemetry
degradation or playback implementation was adopted. Capability profiles,
interfaces, numerical policy parameters and integrated results remain open.
Next action: Gaurav reviews Sections 1 and 3, then shares the editable extract
for teammates to merge their own methods/results. Count pages again in the
assembled report against the 20-page main-report limit. No upload occurred.
'''
with (ROOT/'docs/progress.md').open('a',encoding='utf-8') as f: f.write(progress)
with (ROOT/'docs/decisions.md').open('a',encoding='utf-8') as f:
    f.write('''

## D030 - 2026-12-07: Add Introduction and Literature Review writing

Gaurav requested adding Sections 1 and 3 to his report contribution and
reviewing the resulting page length. Adapt the existing background draft
around vendor-restricted visibility, sequence-model context, evaluation
validity and selective prediction. This is authorized report writing, not
a transfer of Nitendra's model/calibration or Marco's telemetry/playback work.
The final model configuration remains undecided by this text. Preserve all
existing research definitions, pending interfaces and empirical limitations.
The expanded six-page extract remains a draft for review and team integration;
it does not complete the shared report or its pending experiments.
''')
checklist = ROOT/'planning/checklist.md'
lines = checklist.read_text(encoding='utf-8').splitlines()
for i,line in enumerate(lines):
    if line.startswith('| REPORT-01 '):
        lines[i] = line.rstrip().removesuffix('|').rstrip()+'; 2026-12-07: user-requested Sections 1 and 3 added in new expanded extract, 2,543 words / six Word-rendered pages / nine references. Existing Sections 2 and 4-6 and original files preserved; all six pages and package/text/link checks passed. User review and team merge pending; D030 records writing-only expansion |'
checklist.write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('Recorded six-page verification, integration guide, D030, progress and REPORT-01 review gates.')
