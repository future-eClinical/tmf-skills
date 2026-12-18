"""Map a sponsor's or CRO's own TMF index onto the TMF Reference Model v3.3.1 and list the gaps.

Usage:
  python3 map_index.py INDEX.xlsx|csv [--sheet NAME] [--num-col COL] [--name-col COL] [--level-col COL]
                       [--model-version 3.3.1] [--out PREFIX]
Writes PREFIX_mapping.csv (one row per index row) and PREFIX_report.md (summary and gaps).
Columns are found by name ("artifact #", "number", "code" / "artifact name", "document type", "name");
pass --num-col / --name-col when the guess is wrong.
"""
import argparse, csv, re
from collections import Counter
import pathlib as _pl, sys as _sys
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))  # so 'python3 -I' finds tmf_lookup
from tmf_lookup import Matcher, confidence, read_table, find_column, norm_num, tokens, NOISE

ap = argparse.ArgumentParser()
ap.add_argument('index')
ap.add_argument('--sheet')
ap.add_argument('--num-col')
ap.add_argument('--name-col')
ap.add_argument('--level-col')
ap.add_argument('--model-version', default='',
                help='Reference Model version the index was built on, if known (for example 3.2). '
                     'Anything other than 3.3.1 means number matches are not trusted.')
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
level_col = a.level_col or find_column([h for h in head if h not in (num_col, name_col)], 'level')
print(f'Columns used: number = {num_col!r}, name = {name_col!r}, level = {level_col!r}')
trust_numbers = a.model_version.strip() in ('3.3.1', 'v3.3.1')
if not trust_numbers:
    print('Model version of the index not given as 3.3.1: number matches are marked for checking. '
          'Pass --model-version 3.3.1 if the index uses v3.3.1 numbers.')

m = Matcher()


def similar(a, b):
    x, y = set(tokens(a)) - NOISE, set(tokens(b)) - NOISE
    return len(x & y) / max(1, len(x | y))


CONFIRMED = ('Same number and name', 'Same number, similar name', 'Same number, a sub-artifact name', 'Name matches the model')
LEVELS = {'trial': 'trial_level', 'study': 'trial_level', 'country': 'country_level', 'site': 'site_level'}


def parts(name):
    """A combined row such as 'IB & SmPC' or 'CV/GCP cert - PI & Sub-I' split into its parts."""
    bits = [b.strip() for b in re.split(r'\s*(?:&|\+|;|\band\b|\bincl\.?|\bincluding\b|(?<=[A-Za-z]{2})\s*/\s*(?=[A-Za-z]{2}))\s*', name, flags=re.I)]
    bits = [b for b in bits if len(tokens(b)) >= 1]
    return bits if len(bits) > 1 else []


out, covered, possible = [], Counter(), Counter()
for i, r in enumerate(rows, 1):
    name = (r.get(name_col) or '').strip() if name_col else ''
    raw = (r.get(num_col) or '').strip() if num_col else ''
    level = (r.get(level_col) or '').strip() if level_col else ''
    num = norm_num(raw)
    # The level (Site, Country, Trial) helps pick the zone for generic artifacts.
    res = m.search(f'{name} {level}' if level else name, 3) if name else []
    rec = {'row': r.get('_sheet_row', i), 'your_number': raw, 'your_name': name, 'your_level': level, 'model_artifact': '', 'model_name': '',
           'core_or_recommended': '', 'match': '', 'also_maps_to': '', 'note': '', 'other_candidates': '',
           'decision': '', 'final_artifact': '', 'reviewer': '', 'date': '', 'rationale': ''}
    notes = []
    if num and num in m.by_num:
        art = m.by_num[num]
        s_name = similar(name, art['artifact_name']) if name else 1
        subs = [x.strip() for x in art['sub_artifacts'].split(';') if x.strip()]
        s_sub = max((similar(name, x) for x in subs), default=0) if name else 0
        rec.update(model_artifact=num, model_name=art['artifact_name'], core_or_recommended=art['core_or_recommended'])
        name_points_elsewhere = res and res[0]['artifact'] != num and confidence(res, name) in ('high', 'medium')
        if not name or (s_name >= 0.65 and not name_points_elsewhere):
            rec['match'] = 'Same number and name' if s_name == 1 or not name else 'Same number, similar name'
        elif s_sub >= 0.65 and not name_points_elsewhere:
            rec['match'] = 'Same number, a sub-artifact name'
        else:
            rec['match'] = 'Same number, different name: check'
        if name_points_elsewhere:
            notes.append(f"The name looks more like {res[0]['artifact']} {res[0]['artifact_name']}")
        if not trust_numbers and rec['match'] in CONFIRMED:
            rec['match'] = 'Same number (index version not confirmed as v3.3.1): check'
    elif res:
        top = res[0]
        exact = top['matched_on'] in ('artifact name', 'sub-artifact') and similar(name, top['matched_text']) >= 0.8
        rec.update(model_artifact=top['artifact'], model_name=top['artifact_name'], core_or_recommended=top['core_or_recommended'],
                   match='Name matches the model' if exact else f'Suggested from the name ({confidence(res, name)} confidence): check',
                   other_candidates='; '.join(f"{x['artifact']} {x['artifact_name']}" for x in res[1:]))
        if num:
            notes.append(f'Your number {num} is not in v3.3.1 (possibly retired or renumbered, or company-specific)')
        elif raw:
            notes.append('Your number is not in the model format')
    else:
        rec['match'] = 'No match: company-specific or needs a person'
        if num:
            notes.append(f'Your number {num} is not in v3.3.1 (possibly retired or renumbered, or company-specific)')
    # Combined rows: one company row covering several model artifacts.
    extra = []
    for b in parts(name):
        rb = m.search(f'{b} {level}' if level else b, 1)
        if rb and confidence(rb, b) != 'low' and rb[0]['artifact'] not in (rec['model_artifact'], *extra):
            extra.append(rb[0]['artifact'])
    if extra:
        rec['also_maps_to'] = '; '.join(f"{n} {m.by_num[n]['artifact_name']}" for n in extra)
        notes.append('Combined row: may cover several model artifacts (one-to-many); consider splitting it')
        if rec['match'] in CONFIRMED:
            rec['match'] += ' (combined row): check'
    for n in extra:
        possible[n] += 1
    # Level: compare the company's level with the levels the model keeps the artifact at.
    if level and rec['model_artifact']:
        art = m.by_num[rec['model_artifact']]
        said = [col for w, col in LEVELS.items() if w in level.lower()]
        if said and not any(art[c] == 'Y' for c in said):
            notes.append(f"Your level '{level}' is not one the model keeps {rec['model_artifact']} at")
            if rec['match'] in CONFIRMED:
                rec['match'] += ' (level differs): check'
    rec['note'] = '. '.join(notes)
    if rec['model_artifact']:
        (covered if rec['match'] in CONFIRMED else possible)[rec['model_artifact']] += 1
    out.append(rec)

with open(f'{a.out}_mapping.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)

kinds = Counter(r['match'] for r in out)
order = {a['artifact']: i for i, a in enumerate(m.model)}
core_first = lambda r: (r['zone'], r['core_or_recommended'] != 'Core', order[r['artifact']])
missing = sorted((r for r in m.model if r['artifact'] not in covered and r['artifact'] not in possible), key=core_first)
pending = sorted((r for r in m.model if r['artifact'] not in covered and r['artifact'] in possible), key=core_first)
core_missing = [r for r in missing if r['core_or_recommended'] == 'Core']
dups = [(n, c) for n, c in covered.items() if c > 1]
L = [f'# Index mapping report', '', f'Index file: {a.index} ({len(out)} rows). Compared with the TMF Reference Model v3.3.1 (250 artifacts).', '',
     '## How the rows matched', '']
L += [f'- {k}: {v}' for k, v in kinds.most_common()]
L += ['', 'Every mapping is a proposal. A person who knows the organisation\'s TMF plan should accept or change every row, '
      'including exact matches, and fill in the decision, final_artifact, reviewer, date and rationale columns.']
if not trust_numbers:
    L += ['', 'The index was not confirmed as built on v3.3.1, so rows were not trusted on their number alone.']
L += ['', f'## Model artifacts with no row in your index ({len(missing)}; {len(core_missing)} Core)', '',
      'Core first within each zone. These may be covered under another name, filed elsewhere, or not used by your organisation. Check each one.', '']
zone = None
for r in missing:
    if r['zone'] != zone:
        zone = r['zone']; L += ['', f"**Zone {r['zone']} {r['zone_name']}**", '']
    L.append(f"- {r['artifact']} {r['artifact_name']} ({r['core_or_recommended']})")
L += ['', f'## Possibly covered, pending review ({len(pending)})', '',
      'Only a suggested, conflicting or combined row points here. Not counted as covered until a person confirms it.', '']
L += [f"- {r['artifact']} {r['artifact_name']} ({r['core_or_recommended']})" for r in pending] or ['- None']
L += ['', f'## Model artifacts with more than one of your rows ({len(dups)})', '',
      'Several company rows on one artifact (many-to-one) is normal when they are sub-artifacts or levels.', '']
L += [f"- {n} {m.by_num[n]['artifact_name']}: {c} rows" for n, c in sorted(dups)] or ['- None']
check = [r for r in out if 'check' in r['match'] or r['match'].startswith('No match') or r['note']]
L += ['', f'## Rows to check ({len(check)})', '']
L += [f"- Row {r['row']}: {r['your_number']} {r['your_name']} → {r['match']}{': ' + r['model_artifact'] + ' ' + r['model_name'] if r['model_artifact'] else ''}{'. ' + r['note'] if r['note'] else ''}" for r in check[:200]]
if len(check) > 200:
    L.append(f'- … and {len(check) - 200} more in the mapping file')
open(f'{a.out}_report.md', 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print(f'{len(out)} rows mapped. {len(missing)} model artifacts not in the index ({len(core_missing)} Core), '
      f'{len(pending)} possibly covered pending review. {len(check)} rows flagged; review every row.')
print(f'Wrote {a.out}_mapping.csv and {a.out}_report.md')
