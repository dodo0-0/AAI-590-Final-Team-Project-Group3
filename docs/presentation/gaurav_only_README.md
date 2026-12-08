# Gaurav presentation contribution

Use output/ppt/AAI590_Gaurav_Intro_EDA_Methodology.pptx. It contains only
Gaurav's contribution, now beginning with the project introduction and EDA,
with no teammate placeholders, model/training section,
playback section or whole-team conclusion.

The deck contains nine slides: cover; project question; supporting cohort
evidence; correlation findings; threat/observation boundary; evaluation design;
abstention definition; outcome accounting; references. Content is slides 2-8.
The nine earlier editable evidence/protocol visuals remain, with an additional
conceptual opening diagram.

The cover names Gaurav SS alone and identifies project introduction, EDA and
evaluation methodology as the contribution. Threat modeling and abstention
remain in the methodology section. Audit/EDA findings support
the methodology; they do not claim ownership of final feature selection or
model development. The Assignment 4.1 and 5.1 submission work remains separate.

Use gaurav_project_opening_script.md for the matching narration. Native speaker
notes also contain the script and source URLs. The target is about 4:20,
including the short cover/project opening and six existing narration segments.
There is no proposed
whole-team speaking allocation in this script. Actual speaking time still
needs rehearsal.

Share this contribution-only deck with teammates so they can add their own
parts to the assembled team presentation. The final team presentation's time,
speaker participation and required content must be checked after integration.
This file does not assign unfinished work to a particular teammate.

The earlier AAI590_Team_Draft_Gaurav_Contribution.pptx and
presentation_script_and_handoff.md are historical shared drafts containing
insertion slides. They are superseded for Gaurav's current handoff. The
eight-slide Contribution_Only deck and its earlier script are also historical;
the Intro_EDA_Methodology version is current. The PDF report is unchanged.

## Recreate this extract

```powershell
.\.venv\Scripts\python.exe scripts/extract_gaurav_only_deck.py
.\.venv\Scripts\python.exe scripts/add_gaurav_project_intro.py
.\scripts\render_team_deck.ps1 -InputPath '.\output\ppt\AAI590_Gaurav_Intro_EDA_Methodology.pptx' -RenderPath '.\results\presentation_gaurav_intro_2026-12-06\render'
```

The extract preserves the earlier shared draft and native charts, workbooks,
diagrams, table, notes, fonts and geometry. Removed slides and notes are
physically absent from the new PowerPoint package, with its relationships
and metadata updated. The renderer opens the new deck read-only in native
PowerPoint. Private checks and renders are under
results/presentation_gaurav_intro_2026-12-06/.
