# Marco's Contribution Extract — Observable-Quality Interface and Masks

Marco Gonzalez Ortiz

> Insertion note for the team: the two sections below extend
> `AAI590_Report.docx`. Section 1 slots into Methodology after §4.4
> (as §4.5); Section 2 slots into Results after the existing methodology
> results paragraph. Claims are limited to executed and hashed artifacts;
> the AP-2 interface remains a proposed contract pending team sign-off.

## 1. Methodology: Observable-Quality Interface and Masks

Detection reliability under restricted telemetry depends on separating three
conditions that a raw feature matrix cannot distinguish: a measurement that
was never exposed by the implementation, a report that failed to arrive, and
a report that arrived with an unusable value. This contribution defines and
implements the producer side of the team's observable-quality interface: for
every planned evaluation window, an explicit mask record aligned to the
window's expected report grid.

Each record carries the fixed window identifier from the approved window
manifest, the expected report count (ten for complete windows; the actual
shorter length for retained partial tails), and two aligned mask layers. The
report-availability layer marks, per expected slot, whether the planned
report is observed. The KPI-validity layer marks, per slot and per canonical
radio measurement, whether the value is observed and valid. Mask entries use
three states: observed-valid, known missing or invalid, and unknown. The
states feed the approved abstention policy: completeness is the minimum
observed-valid fraction across a model's required measurements, so a window
with structurally absent or missing measurements can abstain rather than
score. Unknown quality metadata remain unknown rather than being assigned
perfect quality.

The interface also distinguishes structural vendor exposure from transient
loss. A declared exposure profile lists the measurements an implementation
exposes; measurements outside the profile are marked known-invalid and no
value is supplied for them, so a restriction cannot be mistaken for a
briefly missing observation and cannot silently shrink the required set.
Vendor profiles themselves await the team's capability-evidence review, so
this materialization uses the full measurement set as its baseline
condition.

The producer reads the approved manifests and the read-only database
snapshot, verifies input hashes before and after construction, imputes no
values, drops no planned window, and never shifts surviving reports into
vacated slots. Padding and imputed values cannot restore a mask. The record
schema follows the interface proposed by the model-development contribution
and merged through pull request #1; the producer contract itself remains a
proposed agreement pending the team's interface sign-off. Degradation and
playback scenarios (dropped or stale reports) are deliberately out of scope
for this baseline; they remain secondary conditions requiring separate
justification.

## 2. Results: Observable-Quality Mask Materialization

The executed run materialized mask records for the complete planned grid:
4,406 windows, comprising 4,332 complete windows and 74 retained partial
tails, over 43,704 planned report slots across the fixed training,
validation and test partitions (2,669, 838 and 899 windows respectively).
On this clean baseline every planned report is observed and every canonical
measurement is valid at every slot; there are no known-missing or unknown
mask entries. This is an accounting result over the approved grid, not a
detection or calibration performance claim.

Each of the 4,406 exported records passed the consumer-side interface
validator, confirming that the producer's window identifiers, slot-aligned
tri-state masks, finite-value rule and canonical exposure order conform to
the proposed contract. The full test suite passed with 121 cases, including
synthetic cases for missing values, partial tails, restricted exposure
profiles, duplicate references and overwrite refusal. The export, its input
hashes and the reproduction command are recorded in the project repository's
evidence documentation; the artifact itself is shared outside version
control with the team's other result files.

These masks establish the observable-quality inputs the abstention policy
requires on the clean condition. They do not establish vendor restriction
effects, degraded-condition behavior, or detection reliability; those
conclusions require the agreed capability profiles, the model-development
results, and the integrated evaluation that remain pending.

## 3. AI-assistance note

This contribution's code, execution and documentation were drafted with AI
assistance (Claude Code) at Marco's direction; all reported counts derive
from the recorded, hash-verified commands in the repository evidence
documentation.
