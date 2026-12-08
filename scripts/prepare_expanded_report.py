"""Reuse the reviewed contribution and literature sources without altering them."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = (ROOT/'docs/gaurav_final_report_contribution.md').read_text(encoding='utf-8')
background = (ROOT/'docs/assignment_4_1_background.md').read_text(encoding='utf-8')

introduction = '''## 1 Introduction

Intrusion detection in an Open Radio Access Network (O-RAN) depends on the measurements available to it. O-RAN supports programmable control and monitoring (Polese et al., 2023), but an application's required telemetry may not be supported by a particular implementation (Wen et al., 2026). Reliability with rich measurements does not establish reliability with restricted visibility.

The project's primary question is: how reliably can intrusion detection operate when O-RAN vendor implementations expose only a restricted subset of telemetry, and when should it abstain? The intended comparison concerns explicitly justified measurement-availability profiles. Intermittent missing reports and stale observations are different conditions and require separate justification. A vendor's unsupported measurement cannot be treated as a briefly missing value or reconstructed as if it had been observed.

The study uses radio telemetry from NetsLab-5GORAN-IDD (Abed Zadeh et al., 2025). This contribution establishes dataset accounting, a bounded threat model, evaluation definitions and abstention rules. Vendor-specific conclusions and detector effectiveness remain dependent on agreed profiles, model outputs and integrated experiments.'''

literature = '''## 3 Literature Review

### 3.1 O-RAN visibility and cross-layer detection

Polese et al. (2023) connect O-RAN's disaggregated components and open interfaces with data-driven monitoring and security challenges. Architectural openness alone does not establish that every implementation exposes every required measurement.

Wen et al. (2026) address this visibility constraint through TELERAN, a preliminary telemetry-acquisition system. It combines an extended Berkeley Packet Filter (eBPF) kernel filter with user-space protocol parsing and demonstrates integration with OpenAirInterface and srsRAN without modifying their source code. This work investigates obtaining additional visibility. Its acquisition mechanism does not establish the reliability of a detector operating with a restricted measurement set. The distinction motivates evaluating what decisions remain supported when additional telemetry cannot be obtained.

Fard et al. (2026) directly study cross-layer intrusion detection using radio telemetry, network-flow records and their fusion across seven architectures and ten run-disjoint seeds. Radio features matched or exceeded flow features on the reported ROC-AUC and run-level detection measures. Fusion improved detection at the selected one-percent false-positive operating point only for GRU and Transformer, while DoS-to-benign confusion persisted across the tested configurations. These findings show that additional modalities do not consistently improve operating-point performance. They concern the tested dataset and windowed representations, rather than proving that radio measurements are universally sufficient or that particular vendor restrictions are harmless.

### 3.2 Sequence models for intrusion detection

Cho et al. (2014) introduced the gated recurrent unit (GRU) within a translation encoder-decoder. Its gates control retention and updating of a hidden representation across sequence positions. The original language experiments do not establish suitability for O-RAN security.

Cao et al. (2022) provide application evidence through a network intrusion classifier combining convolutional feature extraction and a GRU, evaluated on NSL-KDD, UNSW-NB15 and CIC-IDS2017. Their pipeline also uses sampling, feature selection and attention, so its results cannot be attributed to a GRU alone. Together with the GRU configurations examined by Fard et al. (2026), this supports investigating sequence architectures without importing another study's accuracy or claiming that an architecture resolves restricted visibility. This literature discussion does not select the team's final model or training configuration.

### 3.3 Evaluation validity and selective prediction

Pendlebury et al. (2019) developed TESSERACT to investigate spatial and temporal bias in Android malware classification. Their findings show how evaluation distributions and time relationships can distort apparent effectiveness. This supports scrutiny of collection boundaries and splits, without establishing a shortcut in the present dataset or authenticating independent captures.

Geifman and El-Yaniv (2017) study selective classification, in which a classifier rejects some inputs to trade prediction coverage for error among accepted cases. Their experiments establish this distinction on image benchmarks, rather than an O-RAN quality threshold. Rejection based on unavailable required measurements is also different from rejection based on learned confidence. In security evaluation, reporting accepted-case performance alone leaves unanswered how many attacks received no decision. Coverage and abstained attacks therefore require explicit accounting alongside detection outcomes.'''

expanded = source.replace('Threat Model Evaluation Protocol and Abstention Policy',
    "Gaurav's Contribution Extract with Introduction and Literature Review", 1)
expanded = expanded.replace('## 2 Data Summary', introduction+'\n\n## 2 Data Summary', 1)
expanded = expanded.replace('## 4 Methodology', literature+'\n\n## 4 Methodology', 1)
refs = source.split('## References\n\n', 1)[1].strip().split('\n\n')
wanted = ('Cao,', 'Cho,', 'Fard,', 'Geifman,', 'Pendlebury,', 'Polese,', 'Wen,')
refs += [p for p in background.split('# Works Cited\n\n', 1)[1].strip().split('\n\n')
         if p.startswith(wanted)]
expanded = expanded.split('## References\n\n', 1)[0]+'## References\n\n'+'\n\n'.join(sorted(refs,key=str.casefold))+'\n'
assert expanded.count('## 1 Introduction') == 1
assert expanded.count('## 3 Literature Review') == 1
# Existing data/method/results/conclusion prose remains exactly as reviewed.
for heading, ending in [('## 2 Data Summary','## 4 Methodology'), ('## 4 Methodology','## References')]:
    original = source.split(heading,1)[1].split(ending,1)[0].strip()
    assert original in expanded
out = ROOT/'docs/gaurav_expanded_report_contribution.md'
out.write_text(expanded,encoding='utf-8')
qa = ROOT/'results/expanded_report_contribution_2026-12-07'
qa.mkdir(parents=True,exist_ok=True)
contract = (ROOT/'results/final_report_contribution_2026-12-04/artifact.md').read_text(encoding='utf-8')
contract += '''\n\n## December 7 expansion\n\nThe same retained template and preserved package parts govern this expansion.\nThe earlier template render remains in results/final_report_contribution_2026-12-04/.\nAdd Section 1 Introduction and Section 3 Literature Review; retain Sections 2 and 4-6 verbatim.\nMerge nine APA references with native hyperlinks and a visible contribution-extract subtitle.\nThis supersedes the earlier content-slot exclusions for Sections 1 and 3 and the two-link count.\nNo abstract, final model, model results, new evaluation definition or ownership transfer is added.\nRender and visually inspect every expanded page before delivery.\n'''
(qa/'artifact.md').write_text(contract,encoding='utf-8')
print(f'Prepared {out.relative_to(ROOT)}: {len(expanded.split())} words, {len(refs)} references')
