"""Pre-inspection gap check: which Core artifacts of the TMF Reference Model v3.3.1 have nothing filed
for the trial, for each country and for each site, given how far the study has got.

Usage:
  python3 readiness.py EXPORT.xlsx|csv --stage STAGE [--sheet NAME] [--out PREFIX]
         [--num-col COL] [--site-col COL] [--country-col COL] [--include-recommended]
STAGE (milestones the study has passed):
  startup   01 First Country RA Approval, 02 Clinical Infrastructure Ready
  active    + 03 Site Live, 04 First Monitoring Visit, 11 Ongoing
  dblock    + 08 Database Lock
  closed    + 10 Final Report / Clinical Study Report Approved
Writes PREFIX_gaps.csv and PREFIX_gaps.md.
"""
import argparse, csv
from collections import defaultdict
import pathlib as _pl, sys as _sys
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))  # so 'python3 -I' finds tmf_lookup
from tmf_lookup import load_model, read_table, find_column, norm_num

STAGES = {'startup': {'01', '02'}, 'active': {'01', '02', '03', '04', '11'},
          'dblock': {'01', '02', '03', '04', '11', '08'}, 'closed': {'01', '02', '03', '04', '11', '08', '10'}}
ap = argparse.ArgumentParser()
ap.add_argument('export')
ap.add_argument('--stage', required=True, choices=list(STAGES))
ap.add_argument('--sheet')
ap.add_argument('--out', default='readiness')
ap.add_argument('--num-col')
ap.add_argument('--site-col')
ap.add_argument('--country-col')
ap.add_argument('--include-recommended', action='store_true')
a = ap.parse_args()

rows = read_table(a.export, a.sheet)
head = list(rows[0]) if rows else []
nc = a.num_col or find_column(head, 'artifact #', 'artifact number', 'artifact no', 'artifact id', 'artifact code', 'tmf ref', 'artifact')
sc = a.site_col or find_column(head, 'site')
cc = a.country_col or find_column(head, 'country')
if not nc:
    raise SystemExit('No artifact number column found: pass --num-col.')
print(f'Columns used: artifact={nc!r}, site={sc!r}, country={cc!r}')

have_trial, have_country, have_site = set(), defaultdict(set), defaultdict(set)
sites, countries = set(), set()
for r in rows:
    n = norm_num(r.get(nc, ''))
    if not n:
        continue
    s = (r.get(sc) or '').strip() if sc else ''
    c = (r.get(cc) or '').strip() if cc else ''
    have_trial.add(n)
    if s:
        sites.add(s); have_site[s].add(n)
    if c:
        countries.add(c); have_country[c].add(n)

passed = STAGES[a.stage]
want = {'Core'} | ({'Recommended'} if a.include_recommended else set())
gaps, event, nomile = [], [], []


def due(mile):
    code = mile[:2]
    return code in passed, code


for art in load_model():
    if art['core_or_recommended'] not in want:
        continue
    num = art['artifact']
    for level, flag, mcol in (('Trial', 'trial_level', 'trial_milestone'), ('Country', 'country_level', 'country_milestone'), ('Site', 'site_level', 'site_milestone')):
        if not art[flag]:
            continue
        mile = art[mcol]
        if not mile:
            nomile.append((art, level)); continue
        ok, code = due(mile)
        if code == '05':
            event.append((art, level, mile)); continue
        if not ok:
            continue
        if level == 'Trial':
            if num not in have_trial:
                gaps.append((art, level, '(trial)', mile))
        elif level == 'Country':
            for c in sorted(countries) or ['(no country column)']:
                if num not in have_country.get(c, set()) and not (not countries and num in have_trial):
                    gaps.append((art, level, c, mile))
        else:
            for s in sorted(sites) or ['(no site column)']:
                if num not in have_site.get(s, set()) and not (not sites and num in have_trial):
                    gaps.append((art, level, s, mile))

with open(f'{a.out}_gaps.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['artifact', 'artifact_name', 'zone', 'core_or_recommended', 'level', 'where', 'expected_by_milestone'])
    for art, level, where, mile in gaps:
        w.writerow([art['artifact'], art['artifact_name'], f"{art['zone']} {art['zone_name']}", art['core_or_recommended'], level, where, mile])

L = ['# Inspection readiness: gap report', '',
     f'File: {a.export}. {len(rows)} rows; {len(countries)} countries and {len(sites)} sites found. Stage: {a.stage} (milestones passed: {", ".join(sorted(passed))}).',
     f'Compared with the {" and ".join(sorted(want))} artifacts of the TMF Reference Model v3.3.1. A gap means nothing is filed under that artifact number for that level; it may be filed elsewhere, not apply to this study, or be genuinely missing.', '',
     f'## Gaps by zone ({len(gaps)})', '']
byzone = defaultdict(list)
for g in gaps:
    byzone[f"{g[0]['zone']} {g[0]['zone_name']}"].append(g)
for z in sorted(byzone):
    L += ['', f'**Zone {z}** ({len(byzone[z])})', '']
    grouped = defaultdict(list)
    for art, level, where, mile in byzone[z]:
        grouped[(art['artifact'], art['artifact_name'], level, mile)].append(where)
    for (n, name, level, mile), wh in sorted(grouped.items()):
        L.append(f"- {n} {name} ({level}; expected by {mile}): {', '.join(wh[:12])}{' and %d more' % (len(wh) - 12) if len(wh) > 12 else ''}")
if not gaps:
    L.append('- No gaps found for the milestones passed.')
L += ['', f'## Only if the event happened ({len(event)})', '', 'The model ties these to "05 Significant Study Event". Check whether the event (for example an amendment, a safety issue or a new site) happened in this study.', '']
L += sorted({f"- {art['artifact']} {art['artifact_name']} ({level})" for art, level, m in event})
L += ['', f'## No milestone in the model ({len(nomile)})', '', 'Check whether these apply to this study.', '']
L += sorted({f"- {art['artifact']} {art['artifact_name']} ({level})" for art, level in nomile})
open(f'{a.out}_gaps.md', 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print(f'{len(gaps)} gaps. Wrote {a.out}_gaps.csv and {a.out}_gaps.md')
