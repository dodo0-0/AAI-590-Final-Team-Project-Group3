"""Prepare evidence-based slide data and Gaurav's script, without experiments."""
from collections import Counter
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'docs/presentation'
REPO = 'https://github.com/dodo0-0/AAI-590-Final-Team-Project-Group3'
REV = '0c8c9d39bf653e12856337a44d297dd2b35c6f68'
BASE = REPO+'/blob/'+REV+'/'


def main():
    def read(name):return json.loads((ROOT/'results'/name).read_text())
    cohort=read('cohort_group_manifest_ep1_ep2_2026-11-15.json')
    windows=read('window_manifest_ep1_ep4_2026-11-15.json')
    splits=read('split_manifest_ep1_ep5_2026-11-15.json')
    eda=read('eda_summary_2026-11-24.json')
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    assert cohort['cohort_counts']=={'primary_temporal':43704,'secondary_non_temporal_only':1540}
    assert (windows['complete_windows'],windows['partial_windows'])==(4332,74)
    assert Counter(x['partition'] for x in splits['window_assignments'])=={'train':2669,'validation':838,'test':899}
    assert all(digest(ROOT/'data/radio'/x['path'])==x['sha256'] for x in cohort['input_files'])
    assert sum(eda['cohorts']['primary']['category_counts'].values())==43704
    OUT.mkdir(parents=True,exist_ok=True)
    slides=[]

    def add(kind,title,speaker,seconds,cues,sources=(),**extra):
        slides.append(dict(number=len(slides)+1,kind=kind,title=title,speaker=speaker,
                           seconds=seconds,cues=cues,sources=list(sources),**extra))

    add('cover','Intrusion detection with restricted O-RAN telemetry','Marco Gonzalez Ortiz',15,
        ['Team introduction. Confirm the final shared title after adding the other contributions.'],
        [BASE+'docs/research_scope.md'])
    add('placeholder',"Marco's approach",'Marco Gonzalez Ortiz',75,
        ['Add your approach, observation context and verified implementation work. Write your own narration and cite your actual sources.'],
        prompts=['Approach and observation context','Verified telemetry support','Scope and limitations'])
    add('placeholder',"Marco's telemetry and playback work",'Marco Gonzalez Ortiz',75,
        ['Replace this slide with your actual inputs, conditions, alignment and demonstration. Distinguish structural unavailability from secondary report degradation.'],
        prompts=['Actual inputs and alignment','Implemented conditions or playback','Evidence and demonstration'])

    add('cohort','Source evidence determines the analysis cohort','Gaurav SS',35,[
        'My contribution establishes which data support our analysis and how we evaluate decisions. We audited 45,244 database reports. Matching source measurements and metadata support a primary cohort of 43,704 reports. We retain the other 1,540 separately because their source clocks and identity metadata are uncertain.',
        'The chart shows scenario-label support in that primary cohort. These counts define our evidence base. They do not establish independent captures or detection performance.'],
        [BASE+'docs/reconciliation_findings.md',BASE+'docs/eda_cleaning_addendum.md','https://zenodo.org/records/18923275'],
        footer='Source: Team source-reconciliation and EDA audits',
        cohort=[43704,1540],categories=eda['cohorts']['primary']['category_counts'])

    rs=sorted(v['r'] for v in eda['primary_bler_by_source'].values() if v['r'] is not None)
    add('correlation','Pooled correlation hides file variation','Gaurav SS',35,[
        'The dataset also limits what we can conclude about reducing telemetry. Downlink and uplink block-error rates have a strong pooled correlation, around 0.9755. But individual source files range from about 0.023 to 0.988, and two files have undefined correlation because an input is constant.',
        'That variation means a pooled relationship cannot justify automatically dropping a measurement. It also tells us nothing about which metrics a particular vendor actually exposes.'],
        [BASE+'docs/eda_cleaning_addendum.md'],footer='Source: Team EDA, primary cohort of 43,704 reports',
        correlations=rs,pooled=eda['cohorts']['primary']['bler']['r'],undefined=2)

    add('threat','Define the boundary before making security claims','Gaurav SS',35,[
        'Our analytical boundary begins with recorded radio telemetry. We track the records through audited windows, scores and final decisions. We study the labeled network-activity scenarios without assuming collector compromise, forged telemetry or an automated response.',
        'The small patterns distinguish a measurement that an implementation never exposes from gaps in reports for a supported measurement. These are different conditions. No verified vendor capability profile exists yet, and provenance defects alone do not prove an attack.'],
        [BASE+'docs/threat_model.md',BASE+'docs/research_scope.md'],
        footer='Source: Reviewed threat model and confirmed research scope',
        disclaimer='Illustrative support patterns. Vendor profiles remain unverified')

    add('evaluation','Keep related reports in the same partition','Gaurav SS',35,[
        'The protocol keeps every source file together. The saved primary split has 24 training groups, eight validation groups and eight test groups. Training contains the three grouped cross-validation folds. Learned preprocessing must fit only the relevant training data, and test evaluation follows frozen choices.',
        'Windows contain ten reports in source order, with partial tails retained. These are report-count windows. File separation does not prove capture independence, and two benign test groups cannot substantiate very low false-positive rates.'],
        [BASE+'docs/evaluation_protocol.md'],footer='Source: Approved evaluation protocol EP-1 through EP-6',
        groups=[24,8,8],benign=[6,2,2],windows=[2669,838,899],full_windows=4332,tails=74,
        disclaimer='Capture independence remains unverified. Raw timestamp units only')

    add('policy','Insufficient evidence leads to abstention','Gaurav SS',35,[
        'The policy returns benign, attack or abstain. Completeness uses the lowest observed-valid fraction across required metrics, before imputation. We use each tail\'s actual expected length, so padding or filled values cannot make it look more complete.',
        'Missing quality, an invalid score or an unsupported short input must remain explicit. Required metrics, producer contracts and numerical cutoffs are still pending. This is the documented policy definition, with a tested completeness helper, rather than a completed empirical policy evaluation.'],
        [BASE+'docs/abstention_policy.md',BASE+'src/reliability/completeness.py'],
        footer='Source: Abstention-policy draft and approved AP-1 completeness definition',
        disclaimer='Required KPIs, numerical cutoffs and producer contracts remain pending')

    add('accounting','Count abstained attacks as unresolved','Gaurav SS',35,[
        'Evaluation retains every cell in this table. An attack can be detected, missed or abstained, and benign cases can also receive any of the three outcomes. An abstained attack stays in the attack denominator and earns no detection credit.',
        'We report coverage alongside full-population detection and unresolved attacks. A lower error rate among accepted cases could hide reduced attack coverage. Our accounting helper tests these definitions. The final detector and integrated policy still need measured outcomes, which my teammates will add.'],
        [BASE+'docs/evaluation_protocol.md',BASE+'src/reliability/outcome_metrics.py'],
        footer='Source: Approved EP-6 outcome accounting',
        disclaimer='Definitions shown. Empirical model and policy outcomes remain pending')

    add('placeholder',"Nitendra's model and training pipeline",'Nitendra Tiwari',50,
        ['Add the actual final model, selected features, architecture and training-only preprocessing. Cite your chosen architecture and implementation. Assignment 5.1 is optional scaffolding, not an adopted final model.'],
        prompts=['Actual model architecture and inputs','Training-only preprocessing','Final configuration and hardware'])
    add('placeholder',"Nitendra's learning and calibration results",'Nitendra Tiwari',50,
        ['Replace this slide with actual training/validation histories, calibration evidence and the documented selection procedure. Keep the test set out of tuning and distinguish developmental validation from final test reporting.'],
        prompts=['Actual learning curves','Validation and calibration evidence','Frozen choices before test'])
    add('placeholder',"Nitendra's model demonstration and evaluation",'Nitendra Tiwari',50,
        ['Add a representative real input/output example, supported evaluation metrics and a measured throughput or inference-latency demonstration. State device, batch size, timed stages and units. Do not reuse training-loop duration as inference throughput.'],
        prompts=['Representative real input and output','Measured throughput or latency','Metrics, coverage and denominators'])
    add('placeholder','Team conclusion','Nitendra Tiwari',15,
        ['After adding real results, summarize what they support about restricted visibility, the most important limitation and the next step. Do not substitute the assignment smoke test for the research conclusion.'],
        prompts=['Finding supported by actual results','Most important limitation','Next step'])
    add('references','References','Backup',0,
        ['Reference slide. Add the references for model architectures, tools and any new teammate figures before recording.'],
        ['https://zenodo.org/records/18923275',REPO+'/tree/'+REV],
        refs=[
            'Abed Zadeh, F., Civciss, A., Wickrama Arachchilage, V. R., Liyanage, M., & Sandeepa, C. (2025). 5G open radio access network multi-modal intrusion detection dataset (NetsLab-5GORAN-IDD) [Data set]. Zenodo.',
            'dodo0-0. (2026). AAI-590-Final-Team-Project-Group3 (revision 0c8c9d3) [Computer software]. GitHub.'
        ])

    assert len(slides)==14 and sum(s['seconds'] for s in slides)==540
    visuals=[{'slide':4,'visual':'Primary/secondary cohort chart'},
             {'slide':4,'visual':'Primary scenario-label count chart'},
             {'slide':5,'visual':'File-level BLER correlations and pooled reference'},
             {'slide':6,'visual':'Observation and trust-boundary pipeline'},
             {'slide':6,'visual':'Structural absence versus report gaps'},
             {'slide':7,'visual':'Grouped split and nested training CV'},
             {'slide':7,'visual':'Ten-report windows with a retained tail'},
             {'slide':8,'visual':'Quality-first abstention decision tree'},
             {'slide':9,'visual':'Truth-by-three-outcome accounting matrix'}]
    content={'title':'Intrusion Detection with Vendor-Restricted O-RAN Telemetry',
             'date':'2026-12-06','scope':'Gaurav contribution plus clearly marked teammate insertion slides',
             'slides':slides,'visualizations':visuals,'font':'Arial','slide_size_points':[960,540],
             'total_target_seconds':540,'sources_revision':REV,'model_experiments_executed':False}
    (OUT/'gaurav_team_deck_content.json').write_text(json.dumps(content,indent=2),encoding='utf-8')

    elapsed=0;lines=['# Presentation script and team handoff','',
        'Gaurav\'s contribution is ready for review. Marco and Nitendra must replace their marked slides and add their narration before recording. This is not a completed team presentation.','',
        'Target: 9 minutes. The brief contains both an under-10-minute instruction and an 8-12-minute team range; 9 minutes satisfies both. Actual duration must be checked in rehearsal.','',
        '## Proposed speaking allocation','',
        '| Slides | Speaker | Target |','| --- | --- | --- |',
        '| 1-3 | Marco Gonzalez Ortiz | 2:45 |','| 4-9 | Gaurav SS | 3:30 |',
        '| 10-13 | Nitendra Tiwari | 2:45 |','| 14 | References, unspoken backup | 0:00 |','',
        'These are proposed presentation speaking roles, not changes to implementation ownership. Each speaker\'s target exceeds two minutes. Keep the final video between eight minutes and less than ten minutes.','',
        '## Gaurav speaking script','']
    timings={}
    for s in slides:
        start=elapsed;elapsed+=s['seconds'];timings[s['number']]=(start,elapsed)
        if s['speaker']=='Gaurav SS':
            clock=lambda x:f'{x//60}:{x%60:02}'
            lines.extend([f"### Slide {s['number']}  {s['title']}",'',
                          f"Target {clock(start)}-{clock(elapsed)}. About 35 seconds including pointing and transitions.",''])
            lines.extend([c+'\n' for c in s['cues']])
    words=sum(len(c.split()) for s in slides if s['speaker']=='Gaurav SS' for c in s['cues'])
    lines += ['## Before the team records','',
        'Replace slides 2-3 and 10-13 with the teammates\' actual work. The existing cover and the six completed Gaurav slides can remain. Model architecture, training, empirical results and input/output or throughput demonstration are team additions, not fabricated placeholders with numbers.','',
        'Recheck the nine-visual inventory after editing. These are content exhibits, not logos or decoration. Preserve source citations in native speaker notes and add references for new model and playback content.','',
        'Rehearse and measure each speaker\'s actual time. The proposed schedule is not evidence that the recording meets the timing requirement. The final script will change when the teammates add their sections.','',
        'The Assignment 4.1 and 5.1 submission drafts do not change Gaurav\'s project responsibilities. No model score, training result or throughput measurement is added by this presentation task.','',
        f'Gaurav script word count: {words}. At roughly 125-135 spoken words per minute, allow time for pointing at the visuals within the 3:30 allocation.','',
        '## Sources','',*['- '+s for s in slides[-1]['sources']], '']
    (OUT/'presentation_script_and_handoff.md').write_text('\n'.join(lines),encoding='utf-8')
    summary={'slides':len(slides),'finished_gaurav_slides':[4,5,6,7,8,9],
             'teammate_insertion_slides':[2,3,10,11,12,13],
             'visualizations':visuals,'visual_count':len(visuals),'target_seconds':540,
             'proposed_speaker_seconds':{'Marco Gonzalez Ortiz':165,'Gaurav SS':210,'Nitendra Tiwari':165},
             'gaurav_script_words':words,'raw_inputs_hash_verified':len(cohort['input_files']),
             'new_training_inference_or_scoring':False}
    q=ROOT/'results/presentation_2026-12-06';q.mkdir(parents=True,exist_ok=True)
    (q/'content_validation.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
