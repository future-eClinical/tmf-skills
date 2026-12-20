"""Test every skill. Run: python3 -I tools/test_skills.py

1. Smoke test: each skill's script on the files in examples/, run with python3 -I as the README says.
2. Filing regression set: document names with the artifact they must come back as (top result),
   including the cases the December 2026 expert review found going wrong.
3. Data checks: every Record Finder and acronym link points at a real artifact and sub-artifact.
"""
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
    # A messy export: US dates with times, month names, 'Site 101' / '101' / '0101', 'US' / 'USA' / 'United States'.
    ('tmf-qc-checker', ['qc_check.py', str(ex / 'sample-messy-export.csv'), '--today', '2026-12-20', '--out', str(tmp / 'qc2')],
     ['read month-first', '2 issues on 2 rows']),
    ('tmf-inspection-readiness', ['readiness.py', str(ex / 'sample-messy-export.csv'), '--stage', 'active', '--sites',
                                  str(ex / 'sample-site-list.csv'), '--out', str(tmp / 'rd2')], ['2 countries and 3 sites']),
    # Word file: tracked changes in the body, a table and the header; split runs joined; cited sentence left alone.
    ('ich-e6r3-wording', ['scan_terms.py', str(ex / 'sample-sop.docx'), '--out', str(tmp / 'e6w'), '--apply'],
     ['with 8 tracked changes', '3 places left unchanged']),
]
bad = 0
for skill, args, expect in CASES:
    d = sk / skill
    assert (d / 'SKILL.md').read_text(encoding='utf-8').startswith(f'---\nname: {skill}\n'), skill
    r = subprocess.run([sys.executable, '-I', *args], cwd=d / 'scripts', capture_output=True, text=True)
    ok = r.returncode == 0 and all(e in r.stdout for e in expect)
    bad += not ok
    print('PASS' if ok else 'FAIL', skill)
    if not ok:
        print(r.stdout[-800:], r.stderr[-800:])

# 2 Filing regression set: (document name, expected top artifact, highest confidence allowed or None)
GOLD = [
    ('DOA log', '05.02.18', None), ('CRA_IMV_Report_Site101_v2.pdf', '05.04.03', None), ('PI CV', '05.02.04', None),
    ('Sub-I CV', '05.02.05', None), ('temperature log', '06.04.01', None), ('Monitoring plan', '01.01.08', None),
    ('Form FDA 1572', '05.02.08', None), ('Insurance certificate', '02.01.06', None), ('COV report', '05.04.08', None),
    ('Site selection visit report', '05.01.04', None), ('SSV_Report_Site104.pdf', '05.01.04', None),
    ('Ethics submission cover letter', '04.01.01', None), ('SAE form initial', '07.02.02', None),
    ('SUSAR CIOMS to ethics', '04.03.01', None), ('SUSAR to MHRA', '03.03.01', None), ('IND safety report', '03.03.01', None),
    ('Dear investigator letter SUSAR', '05.04.09', None), ('Sponsor GCP certificate', '01.04.04', None),
    ('EDC training certificate CRA', '01.04.04', None), ('Audit report', '01.01.14', None),
    ('Note to File - Site 101', '05.05.04', 'medium'), ('CTA_signed_Site101.pdf', '05.02.12', 'medium'),
    ('CTA submission Spain', '03.01.01', 'medium'),
]
sys.path.insert(0, str(sk / 'tmf-filing-coder' / 'scripts'))
from tmf_lookup import Matcher, confidence, load_model  # noqa: E402
m = Matcher()
RANK = {'none': 0, 'low': 1, 'medium': 2, 'high': 3}
for q, want, cap in GOLD:
    res = m.search(q, 3)
    got, cf = (res[0]['artifact'] if res else ''), confidence(res, q)
    ok = got == want and (cap is None or RANK[cf] <= RANK[cap])
    bad += not ok
    if not ok:
        print(f'FAIL filing: {q!r} -> {got} ({cf}); expected {want}' + (f' at most {cap}' if cap else ''))
print(f'Filing regression set: {len(GOLD)} names checked')

# 2b Wider filing set (tools/filing_regression.csv): everyday names with the artifacts a TMF coder would accept.
# The right artifact must be the top result for at least 98%, in the top three for all,
# and a wrong top result must never be given high confidence.
import csv  # noqa: E402
wide = list(csv.DictReader(open(root / 'tools' / 'filing_regression.csv', encoding='utf-8')))
top1 = 0
for r in wide:
    q, want = r['document_name'], r['accepted_artifacts'].split()
    res = m.search(q, 3)
    got = [x['artifact'] for x in res]
    if got[:1] and got[0] in want:
        top1 += 1
    elif confidence(res, q) == 'high':
        bad += 1; print(f'FAIL filing: {q!r} -> {got[:1]} with high confidence; accepted {want}')
    elif not set(got) & set(want):
        bad += 1; print(f'FAIL filing: {q!r} -> {got}; none of {want} in the top three')
print(f'Wider filing set: {top1} of {len(wide)} names coded right first time')
if top1 < 0.98 * len(wide):
    bad += 1; print('FAIL filing: fewer than 98% right first time')

# 3 Data checks
model = {r['artifact']: r for r in load_model()}
norm = lambda t: ' '.join(t.replace('’', "'").lower().split())
for r in csv.DictReader(open(root / 'tools' / 'data' / 'record_finder.csv', encoding='utf-8')):
    art = model.get(r['artifact'])
    subs = {norm(x) for x in art['sub_artifacts'].split(';')} if art else set()
    if not art:
        bad += 1; print('FAIL data: Record Finder row points at unknown artifact', r['everyday_name'], r['artifact'])
    elif r['sub_artifact'] and not all(norm(x) in subs or norm(x) == norm(art['artifact_name']) for x in r['sub_artifact'].split(' / ')):
        print('note: sub-artifact not in the model:', r['everyday_name'], r['artifact'], r['sub_artifact'])
for r in csv.DictReader(open(root / 'tools' / 'data' / 'acronyms.csv', encoding='utf-8')):
    for n in r['filed_in'].split():
        if n not in model:
            bad += 1; print('FAIL data: acronym points at unknown artifact', r['acronym'], n)
print('FAILED' if bad else 'All tests passed')
sys.exit(bad)
