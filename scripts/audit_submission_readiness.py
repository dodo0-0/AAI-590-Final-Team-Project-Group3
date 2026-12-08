"""Inventory saved notebooks and source files without executing or modifying them."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'results/readme_submission_2026-12-08'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    notebooks = []
    for path in [ROOT/'AAI590_Data_Cleaning_EDA.ipynb', *sorted((ROOT/'notebooks').glob('*.ipynb'))]:
        nb = json.loads(path.read_text(encoding='utf-8'))
        code = [c for c in nb['cells'] if c['cell_type']=='code']
        outputs = [o for c in code for o in c.get('outputs',[])]
        imports = sorted(set(re.findall(r'^\s*(?:import|from)\s+([\w.]+)',
            '\n'.join(''.join(c.get('source',[])) for c in code), re.MULTILINE)))
        notebooks.append({
            'path': path.relative_to(ROOT).as_posix(),
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'code_cells': len(code),
            'cells_with_execution_count': sum(c.get('execution_count') is not None for c in code),
            'saved_outputs': len(outputs),
            'output_types': dict(Counter(o['output_type'] for o in outputs)),
            'saved_errors': [{'name':o.get('ename'),'message':o.get('evalue')}
                for o in outputs if o['output_type']=='error'],
            'imports': imports,
            'notebook_pdf': f'output/notebook_pdfs/{path.stem}.pdf',
            'notebook_pdf_exists': (ROOT/'output/notebook_pdfs'/f'{path.stem}.pdf').is_file(),
        })
    inventory = json.loads((ROOT/'results/radio_inventory_2026-11-13.json').read_text(encoding='utf-8'))
    table = inventory['database']['tables']['lower_layer_data']
    result = {
        'date':'2026-12-08',
        'method':'saved-output inspection only; no notebook execution or PDF export',
        'readme_template_sha256':hashlib.sha256((ROOT/'Instruction-README_GitHub-AAI (12).docx').read_bytes()).hexdigest(),
        'notebooks':notebooks,
        'database_columns':[c['name'] for c in table['columns']],
        'database_column_count':len(table['columns']),
        'project_python_files':[p.relative_to(ROOT).as_posix() for directory in ('src','tests','scripts')
                                for p in sorted((ROOT/directory).rglob('*.py'))],
        'local_git_checkout':(ROOT/'.git').exists(),
        'local_merged_model_module':(ROOT/'src/reliability/gru_pipeline.py').exists(),
    }
    (OUT/'submission_inventory.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
