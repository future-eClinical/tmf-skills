"""Smoke test every skill's script on the files in examples/. Run: python3 -I tools/test_skills.py"""
import pathlib, subprocess, sys, tempfile
root = pathlib.Path(__file__).resolve().parent.parent
ex, sk = root / 'examples', root / 'skills'
tmp = pathlib.Path(tempfile.mkdtemp())
CASES = [
    ('tmf-filing-coder', ['find_artifact.py', 'DOA log', 'CRA_IMV_Report_Site101_v2.pdf'], ['05.02.18', '05.04.03']),
    ('tmf-acronym-explainer', ['acronym.py', 'SUSAR', 'ALCOA+'], ['Suspected Unexpected', 'Attributable']),
    ('tmf-index-mapper', ['map_index.py', str(ex / 'sample-company-index.xlsx'), '--out', str(tmp / 'map')], ['9 rows mapped']),
    ('tmf-qc-checker', ['qc_check.py', str(ex / 'sample-etmf-export.csv'), '--today', '2026-12-17', '--out', str(tmp / 'qc')], ['14 issues on 9 rows']),
    ('tmf-inspection-readiness', ['readiness.py', str(ex / 'sample-etmf-export.csv'), '--stage', 'active', '--out', str(tmp / 'rd')], ['gaps']),
    ('ich-e6r3-wording', ['scan_terms.py', str(ex / 'sample-sop.txt'), '--out', str(tmp / 'e6')], ['to replace']),
]
bad = 0
for skill, args, expect in CASES:
    d = sk / skill
    assert (d / 'SKILL.md').read_text(encoding='utf-8').startswith(f'---\nname: {skill}\n'), skill
    r = subprocess.run([sys.executable, *args], cwd=d / 'scripts', capture_output=True, text=True)
    ok = r.returncode == 0 and all(e in r.stdout for e in expect)
    bad += not ok
    print('PASS' if ok else 'FAIL', skill)
    if not ok:
        print(r.stdout[-800:], r.stderr[-800:])
sys.exit(bad)
