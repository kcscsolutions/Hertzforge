"""What is hashed of each report issued before, written to files to compare between platforms."""
import json, shutil, sys, tempfile
from pathlib import Path

import hertzforge
from hertzforge.report import first_form
from hertzforge.service import reports

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
real, state = first_form.digest, {'name': '', 'n': 0}


def digest(held):
    text = held if isinstance(held, str) else json.dumps(held, sort_keys=True, indent=0, default=str)
    (out / f"{state['name']}.{state['n']}.txt").write_text(text, encoding='utf-8')
    state['n'] += 1
    return real(held)


first_form.digest = digest
for fixture in ('reports_issued_before_forms', 'reports_issued_on_main'):
    path = Path('tests/data') / f'{fixture}.hforge'
    tmp = Path(tempfile.mkdtemp())
    project = hertzforge.load(shutil.copy(path, tmp / path.name))
    for name in list(project):
        if type(project[name]).__name__ != 'Report':
            continue
        state.update(name=f'{fixture}__{name}'.replace(' ', '_'), n=0)
        try:
            reports.export(project, {'name': name, 'path': str(tmp / 'out.html')})
            said = 'written'
        except Exception as error:  # noqa: BLE001
            said = f'{type(error).__name__}: {str(error)[:80]}'
        print(f'{fixture:30s} {name:22s} {state["n"]} hashed  {said}')

# the reports of the golden runs, as tests/test_report_run_judgments.py makes them
import os
sys.path.insert(0, 'tests')
from hertzforge import Project
from hertzforge.core.report import Report
from hertzforge.io import run_convert
from hertzforge.report import render_html
from hertzforge.report.identity import content_hash
import test_report_run_judgments as judged

held = json.load(open('tests/data/reports_of_runs.json', encoding='utf-8'))
for name, made in held.items():
    folder = tempfile.mkdtemp() + '/' + name
    shutil.copytree(os.path.join(judged.GOLDEN, name), folder)
    project = Project.open(run_convert.convert(folder).path)
    state.update(name=f'runs__{name}', n=0)
    page = render_html(Report(made['title'], made['blocks']), project, hertzforge.SI,
                       object_groups=project.object_groups)
    print(f'run {name:18s} {"as it was" if content_hash(page) == made["content"] else "MOVED"}')

# the skew reading that is too uncertain on one platform
import numpy as np
import test_screening_skew as skew
late = 61e-3
both = [30.0 * skew.one_tone(skew.TIME - x) + skew.tones(skew.RATE, 32.0, late=x) for x in (0.0, late)]
print('skew:', skew.estimate_skew(*both, skew.RATE))
