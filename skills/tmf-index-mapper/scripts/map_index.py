"""Map a sponsor's or CRO's own TMF index onto the TMF Reference Model v3.3.1 and list the gaps.

Usage:
  python3 map_index.py INDEX.xlsx|csv [--sheet NAME] [--num-col COL] [--name-col COL] [--out PREFIX]
Writes PREFIX_mapping.csv (one row per index row) and PREFIX_report.md (summary and gaps).
Columns are found by name ("artifact #", "number", "code" / "artifact name", "document type", "name");
pass --num-col / --name-col when the guess is wrong.
"""
import argparse, csv, re
from collections import Counter
import pathlib as _pl, sys as _sys
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))  # so 'python3 -I' finds tmf_lookup
from tmf_lookup import Matcher, confidence, read_table, find_column, norm_num, tokens

ap = argparse.ArgumentParser()
ap.add_argument('index')
ap.add_argument('--sheet')
ap.add_argument('--num-col')
ap.add_argument('--name-col')
ap.add_argument('--out', default='index')
a = ap.parse_args()

rows = read_table(a.index, a.sheet)
if not rows:
    raise SystemExit('No rows found in the file.')
head = list(rows[0])
num_col = a.num_col or find_column(head, 'artifact #', 'artifact number', 'artifact no', 'artifact id', 'ref model', 'rm #', 'number', 'code', '#')
name_col = a.name_col or find_column(head, 'artifact name', 'document type', 'artifact', 'document name', 'name', 'title', 'description')
if name_col == num_col:
    name_col = find_column([h for h in head if h != num_col], 'name', 'title', 'type', 'description')
print(f'Columns used: number = {num_col!r}, name = {name_col!r}')

m = Matcher()


def similar(a, b):
    x, y = set(tokens(a)), set(tokens(b))
    return len(x & y) / max(1, len(x | y))


out, mapped = [], Counter()
for i, r in enumerate(rows, 1):
    name = (r.get(name_col) or '').strip() if name_col else ''
    raw = (r.get(num_col) or '').strip() if num_col else ''
    num = norm_num(raw)
    res = m.search(name, 3) if name else []
    rec = {'row': i, 'your_number': raw, 'your_name': name, 'model_artifact': '', 'model_name': '',
           'core_or_recommended': '', 'match': '', 'note': '', 'other_candidates': ''}
    if num and num in m.by_num:
        art = m.by_num[num]
        s = similar(name, art['artifact_name']) if name else 1
        subs = [x.strip() for x in art['sub_artifacts'].split(';')]
        in_subs = any(similar(name, x) >= 0.6 for x in subs) if name else False
        rec.update(model_artifact=num, model_name=art['artifact_name'], core_or_recommended=art['core_or_recommended'])
        if not name or s >= 0.5:
            rec['match'] = 'Same number and name'
        elif in_subs:
            rec['match'] = 'Same number, a sub-artifact name'
        else:
            rec['match'] = 'Same number, different name: check'
            if res and res[0]['artifact'] != num:
                rec['note'] = f"The name looks more like {res[0]['artifact']} {res[0]['artifact_name']}"
    elif res:
        top = res[0]
        exact = top['matched_on'] in ('artifact name', 'sub-artifact') and similar(name, top['matched_text']) >= 0.8
        rec.update(model_artifact=top['artifact'], model_name=top['artifact_name'], core_or_recommended=top['core_or_recommended'],
                   match='Name matches the model' if exact else f'Suggested from the name ({confidence(res)} confidence): check',
                   other_candidates='; '.join(f"{x['artifact']} {x['artifact_name']}" for x in res[1:]))
        if num:
            rec['note'] = f'Your number {num} is not in v3.3.1'
        elif raw:
            rec['note'] = 'Your number is not in the model format'
    else:
        rec['match'] = 'No match: company-specific or needs a person'
        if num:
            rec['note'] = f'Your number {num} is not in v3.3.1'
    if rec['model_artifact']:
        mapped[rec['model_artifact']] += 1
    out.append(rec)

with open(f'{a.out}_mapping.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)

kinds = Counter(r['match'] for r in out)
missing = [r for r in m.model if r['artifact'] not in mapped]
core_missing = [r for r in missing if r['core_or_recommended'] == 'Core']
dups = [(n, c) for n, c in mapped.items() if c > 1]
L = [f'# Index mapping report', '', f'Index file: {a.index} ({len(out)} rows). Compared with the TMF Reference Model v3.3.1 (250 artifacts).', '',
     '## How the rows matched', '']
L += [f'- {k}: {v}' for k, v in kinds.most_common()]
L += ['', f'## Model artifacts with no row in your index ({len(missing)}; {len(core_missing)} Core)', '',
      'These may be covered under another name, filed elsewhere, or not used by your organisation. Check each one.', '']
zone = None
for r in missing:
    if r['zone'] != zone:
        zone = r['zone']; L += ['', f"**Zone {r['zone']} {r['zone_name']}**", '']
    L.append(f"- {r['artifact']} {r['artifact_name']} ({r['core_or_recommended']})")
L += ['', f'## Model artifacts with more than one of your rows ({len(dups)})', '']
L += [f"- {n} {m.by_num[n]['artifact_name']}: {c} rows" for n, c in sorted(dups)] or ['- None']
check = [r for r in out if 'check' in r['match'] or r['match'].startswith('No match')]
L += ['', f'## Rows to check ({len(check)})', '']
L += [f"- Row {r['row']}: {r['your_number']} {r['your_name']} → {r['match']}{': ' + r['model_artifact'] + ' ' + r['model_name'] if r['model_artifact'] else ''}{'. ' + r['note'] if r['note'] else ''}" for r in check[:200]]
if len(check) > 200:
    L.append(f'- … and {len(check) - 200} more in the mapping file')
open(f'{a.out}_report.md', 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print(f'{len(out)} rows mapped. {len(missing)} model artifacts not in the index ({len(core_missing)} Core). {len(check)} rows to check.')
print(f'Wrote {a.out}_mapping.csv and {a.out}_report.md')
