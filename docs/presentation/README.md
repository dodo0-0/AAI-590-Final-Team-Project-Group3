# Team presentation draft

**Superseded for the current handoff:** Gaurav requested a contribution-only
deck with no teammate placeholders. Use [the current contribution guide](gaurav_only_README.md)
and AAI590_Gaurav_Contribution_Only.pptx. The material below records the older
14-slide shared draft, not the current deliverable.

This deck contains Gaurav's contribution and marked insertion slides for the
other team members. It is not ready to record as a complete team presentation.

## Files

- PowerPoint: output/ppt/AAI590_Team_Draft_Gaurav_Contribution.pptx.
- Gaurav's script and proposed speaking schedule: presentation_script_and_handoff.md.
- Reproducible slide content: gaurav_team_deck_content.json.

Slides 4-9 contain Gaurav's completed section. Slides 2-3 belong to Marco;
slides 10-12 belong to Nitendra. Slide 13 is the shared conclusion to finish
after adding actual results. The cover and references are shared.

The six contribution slides contain nine distinct visualizations: two cohort/
scenario charts, a file-correlation chart, an observation pipeline, an
availability-pattern schematic, a grouped-split diagram, a report-window
diagram, a policy tree and a truth-by-outcome matrix. Schematics explain
definitions rather than claiming measured vendor behavior. All data charts,
diagrams and the outcome table remain editable in PowerPoint.

## Team completion before recording

Marco should replace his insertion slides with the actual approach and
telemetry/playback work and add his script and sources. Nitendra should add
the actual model, training/validation evidence, supported evaluation metrics
and representative input/output or a measured throughput demonstration.
These are content requests for their contributions, not claims they have
completed those implementations. No placeholder contains invented results.

Keep dataset and repository references, and add citations for model
architectures, tools and new figures. Speaker notes on every slide include
the relevant sources or owner instructions. Remove the visible insertion
instructions after replacing the unfinished slides.

The proposed timing is Marco 2:45, Gaurav 3:30 and Nitendra 2:45, totaling
9:00. This fits both the under-ten-minute instruction and the 8-12-minute
team range. Each person must actually speak for at least two minutes.
Measure the final video and rehearse the completed script; allocations are
targets, not timing evidence. The minimum eight visualizations applies to
the final team deck, so recheck it after changes.

Assignment 4.1 and 5.1 were submission support and do not expand Gaurav's
responsibilities. This deck does not introduce a model experiment or use the
assignment GRU as the team's final model. Pending KPI contracts, thresholds,
vendor profiles and empirical results remain pending.

## Rebuild

```powershell
.\.venv\Scripts\python.exe scripts/prepare_gaurav_presentation.py
.\scripts\build_gaurav_team_deck.ps1
.\.venv\Scripts\python.exe scripts/add_native_presentation_charts.py
.\scripts\render_team_deck.ps1
```

The content preparation reads existing audit/manifests and verifies the 50
raw input hashes. It performs no training, inference or threshold selection.
The authoring helper creates native diagrams, an editable table and speaker
notes in a private candidate deck. The package patch adds three native charts
with generated embedded XLSX data and explicit Arial formatting. The final
PowerPoint renderer opens the result read-only and exports slide images for
review. No existing user workbook or presentation is edited or closed.

This session exposes neither Spaces presentation creation/connection nor the
bundled Artifact Tool package or dependency loader. The attempted Artifact
Tool import failed with Module not found. Native Office automation is the
local fallback, without installing a replacement presentation library.
PowerPoint's background AddChart/AddChart2 methods also failed, so chart
objects and their data are supplied through OOXML rather than screenshots.
PowerPoint renders and private package/layout checks live under
results/presentation_2026-12-06/. No presentation, file or message has been
uploaded, sent or submitted by creating this local draft.
