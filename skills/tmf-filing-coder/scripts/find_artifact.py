"""Find where a document belongs in the TMF Reference Model v3.3.1.

Usage:
  python3 find_artifact.py "CRA_IMV_Report_Site101_v2.pdf" ["another name" ...]
  python3 find_artifact.py --list names.txt [--csv out.csv]     one name per line
Options: --top N (default 3)
"""
import argparse, csv, sys
import pathlib as _pl, sys as _sys
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))  # so 'python3 -I' finds tmf_lookup
from tmf_lookup import Matcher, confidence, placement, levels, ambiguity_notes

ap = argparse.ArgumentParser()
ap.add_argument('names', nargs='*')
ap.add_argument('--list')
ap.add_argument('--csv')
ap.add_argument('--top', type=int, default=3)
a = ap.parse_args()
names = list(a.names)
if a.list:
    names += [l.strip() for l in open(a.list, encoding='utf-8-sig') if l.strip()]
if not names:
    ap.error('give at least one document name')

m = Matcher()
rows = []
for n in names:
    res = m.search(n, a.top)
    conf = confidence(res, n)
    notes = ambiguity_notes(n)
    if a.csv:
        top = res[0] if res else None
        rows.append({'document': n, 'artifact': top['artifact'] if top else '', 'artifact_name': top['artifact_name'] if top else '',
                     'zone': top['zone_name'] if top else '', 'section': top['section_name'] if top else '',
                     'core_or_recommended': top['core_or_recommended'] if top else '', 'confidence': conf,
                     'matched_on': f"{top['matched_on']}: {top['matched_text']}" if top else '',
                     'other_candidates': '; '.join(f"{r['artifact']} {r['artifact_name']}" for r in res[1:]),
                     'note': ' '.join(notes)})
        continue
    print(f'\n{n}\n  confidence: {conf}')
    for note in notes:
        print(f'  ambiguous: {note}')
    if not res:
        print('  no match in the model; try other words or describe the document')
    for i, r in enumerate(res, 1):
        print(f'  {i}. {placement(r)}')
        print(f"     levels: {levels(r)} | dating: {r['dating_convention'] or 'not stated'} | matched on {r['matched_on']}: \"{r['matched_text']}\"")
        f = r.get('finder')
        if f:
            print(f"     Record Finder: usually {f['artifact']}{' / ' + f['sub_artifact'] if f['sub_artifact'] else ''} ({f['how_sure']}): {f['why']}")
if a.csv:
    with open(a.csv, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(f'{len(rows)} names coded -> {a.csv}', file=sys.stderr)
