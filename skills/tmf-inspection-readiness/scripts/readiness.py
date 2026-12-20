"""Pre-inspection gap check: which Core artifacts of the TMF Reference Model v3.3.1 have nothing filed
for the trial, for each country and for each site, given how far the study has got.

Usage:
  python3 readiness.py EXPORT.xlsx|csv --stage STAGE [--sheet NAME] [--out PREFIX]
         [--num-col COL] [--site-col COL] [--country-col COL] [--level-col COL] [--status-col COL]
         [--sites FILE] [--closed-sites 101,102] [--not-applicable FILE] [--product drug|device|both]
         [--include-recommended]
STAGE (milestones the study has passed):
  startup   01 First Country RA Approval, 02 Clinical Infrastructure Ready
  active    + 03 Site Live, 04 First Monitoring Visit, 06 Annual IRB/IEC Renewal, 11 Ongoing
  dblock    + 08 Database Lock
  closed    + 09 Close-out Monitoring Visit / Site Closed (every site), 10 Final Report / CSR Approved
Sites closed during an active study: --closed-sites (their 09 artifacts are checked too).
Writes PREFIX_gaps.csv and PREFIX_gaps.md.
"""
import argparse, csv, re
from collections import Counter, defaultdict
import pathlib as _pl, sys as _sys
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))  # so 'python3 -I' finds tmf_lookup
from tmf_lookup import load_model, read_table, find_column, norm_num, site_key, country_key, EU_EEA_UK

MILESTONES = {
    '01': 'First Country RA Approval', '02': 'Clinical Infrastructure Ready', '03': 'Site Live / Ready / Open for Enrollment',
    '04': 'First Monitoring Visit', '05': 'Significant Study Event', '06': 'Annual IRB / IEC Renewal', '08': 'Database Lock',
    '09': 'Close-out Monitoring Visit / Site Closed', '10': 'Final Report / Clinical Study Report Approved', '11': 'Ongoing',
}
STAGES = {'startup': {'01', '02'}, 'active': {'01', '02', '03', '04', '06', '11'},
          'dblock': {'01', '02', '03', '04', '06', '11', '08'}, 'closed': {'01', '02', '03', '04', '06', '11', '08', '09', '10'}}
# Recommended artifacts that inspectors usually ask for first. Always checked, and labelled.
PRIORITY = {'01.01.01', '01.01.03', '01.01.16', '03.01.01'}
# Statuses that do not count as filed.
NOT_FINAL = re.compile(r'(?i)draft|superseded|withdrawn|obsolete|rejected|returned|in progress|pending|awaiting|in review|in qc|qc fail|cancel|void|deleted|unclassified')
ap = argparse.ArgumentParser()
ap.add_argument('export')
ap.add_argument('--stage', required=True, choices=list(STAGES))
ap.add_argument('--sheet')
ap.add_argument('--out', default='readiness')
for c in ('num', 'site', 'country', 'level', 'status'):
    ap.add_argument(f'--{c}-col')
ap.add_argument('--sites', help='file with the study site list (one site per line, optionally "site,country")')
ap.add_argument('--closed-sites', default='', help='comma-separated sites already closed in an active study')
ap.add_argument('--not-applicable', help='file of artifact numbers that do not apply to this study, one per line')
ap.add_argument('--product', choices=['drug', 'device', 'both'], default='drug',
                help='drug (default) skips the device-only artifacts')
ap.add_argument('--include-recommended', action='store_true')
a = ap.parse_args()

rows = read_table(a.export, a.sheet)
head = list(rows[0]) if rows else []
nc = a.num_col or find_column(head, 'artifact #', 'artifact number', 'artifact no', 'artifact id', 'artifact code', 'tmf ref', 'artifact')
sc = a.site_col or find_column(head, 'site')
cc = a.country_col or find_column(head, 'country')
lc = a.level_col or find_column(head, 'level')
stc = a.status_col or find_column(head, 'status', 'state', 'lifecycle')
if not nc:
    raise SystemExit('No artifact number column found: pass --num-col.')
print(f'Columns used: artifact={nc!r}, site={sc!r}, country={cc!r}, level={lc!r}, status={stc!r}')

model = load_model()
not_applicable = set()
if a.not_applicable:
    not_applicable = {norm_num(l) for l in open(a.not_applicable, encoding='utf-8-sig') if norm_num(l)}
if a.product == 'drug':
    not_applicable |= {r['artifact'] for r in model if '(Device)' in r['artifact_name']}

have_trial, have_country, have_site = set(), defaultdict(set), defaultdict(set)
sites, countries, site_country = set(), set(), {}
coded_sites, coded_countries = set(), set()
excluded = 0
for r in rows:
    # 'Site 101', '101' and '0101' are one site; 'US', 'USA' and 'United States' one country.
    s = site_key(r.get(sc) or '') if sc else ''
    c = country_key(r.get(cc) or '') if cc else ''
    if s:
        sites.add(s)
        if c:
            site_country.setdefault(s, c)
    if c:
        countries.add(c)
    n = norm_num(r.get(nc, ''))
    if not n:
        continue
    if stc and NOT_FINAL.search(r.get(stc) or ''):
        excluded += 1
        continue
    lv = (r.get(lc) or '').strip().lower() if lc else ''
    if lv:
        level = 'site' if 'site' in lv else 'country' if 'country' in lv else 'trial'
    else:
        level = 'site' if s else 'country' if c else 'trial'
    if level == 'site' and s:
        have_site[s].add(n); coded_sites.add(s)
    elif level == 'country' and c:
        have_country[c].add(n); coded_countries.add(c)
    else:
        have_trial.add(n)

expected_sites = []
if a.sites:
    for line in open(a.sites, encoding='utf-8-sig'):
        bits = [b.strip() for b in line.split(',')]
        if bits and bits[0]:
            if site_key(bits[0]).lower() in ('site', 'site number', 'site id', 'site no'):
                continue   # header line
            expected_sites.append(site_key(bits[0]))
            if len(bits) > 1 and bits[1]:
                site_country.setdefault(site_key(bits[0]), country_key(bits[1])); countries.add(country_key(bits[1]))
    sites |= set(expected_sites)
closed_sites = {site_key(x) for x in a.closed_sites.split(',') if x.strip()}
unknown_closed = sorted(closed_sites - sites)
if unknown_closed:
    print('Not in the export or site list, check the spelling: --closed-sites', ', '.join(unknown_closed))

passed = STAGES[a.stage]
want = {'Core'} | ({'Recommended'} if a.include_recommended else set())
gaps, event, nomile, unknown, skipped = [], [], [], [], []


def applies(art, level, where):
    """False when the artifact clearly does not apply at this place."""
    n = art['artifact']
    if n == '05.02.08':   # Form FDA 1572: investigators under a US IND
        c = site_country.get(where, '')
        return not c or c == 'United States'
    if n == '06.02.01' and level == 'Country':   # QP certification: EU/EEA and UK
        return where in EU_EEA_UK
    return True


for art in model:
    num = art['artifact']
    priority = num in PRIORITY and art['core_or_recommended'] == 'Recommended'
    if art['core_or_recommended'] not in want and not priority:
        continue
    if num in not_applicable:
        skipped.append(art); continue
    for level, flag, mcol in (('Trial', 'trial_level', 'trial_milestone'), ('Country', 'country_level', 'country_milestone'), ('Site', 'site_level', 'site_milestone')):
        if not art[flag]:
            continue
        mile = art[mcol]
        if not mile:
            nomile.append((art, level)); continue
        code = mile[:2]
        if code == '05':
            event.append((art, level, mile)); continue
        if code not in MILESTONES:
            unknown.append((art, level, mile)); continue
        label = mile + (' [inspection priority, Recommended in the model]' if priority else '')
        if level == 'Trial':
            if code in passed and num not in have_trial:
                gaps.append((art, level, '(trial)', label))
        elif level == 'Country':
            if code not in passed:
                continue
            for c in sorted(countries) or ['(no country column)']:
                if countries and not applies(art, level, c):
                    continue
                if num not in have_country.get(c, set()):
                    gaps.append((art, level, c, label))
        else:
            for s in sorted(sites) or ['(no site column)']:
                due = code in passed or (code == '09' and s in closed_sites)
                if not due or (sites and not applies(art, level, s)):
                    continue
                if num not in have_site.get(s, set()):
                    gaps.append((art, level, s, label))

with open(f'{a.out}_gaps.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['artifact', 'artifact_name', 'zone', 'core_or_recommended', 'level', 'where', 'expected_by_milestone'])
    for art, level, where, mile in gaps:
        w.writerow([art['artifact'], art['artifact_name'], f"{art['zone']} {art['zone_name']}", art['core_or_recommended'], level, where, mile])

no_docs_sites = sorted(sites - coded_sites)
no_docs_countries = sorted(countries - coded_countries)
L = ['# Inspection readiness: gap report', '',
     f'File: {a.export}. {len(rows)} rows; {len(countries)} countries and {len(sites)} sites found. '
     f'Stage: {a.stage} (milestones passed: {", ".join(sorted(passed))}).'
     + (f' Sites already closed: {", ".join(sorted(closed_sites))}.' if closed_sites else ''),
     f'Compared with the {" and ".join(sorted(want))} artifacts of the TMF Reference Model v3.3.1, plus {len(PRIORITY)} '
     'Recommended artifacts inspectors usually ask for first (TMF plan, quality plan, risk management plan, regulatory submission).',
     '',
     '"Filed" means a row with that artifact number exists at that level. It does not mean the document is final, correct or QC\'d: '
     'run the QC check as well. A gap means nothing is filed under that artifact number for that level; it may be filed elsewhere, '
     'not apply to this study, or be genuinely missing.',
     '',
     'How levels were read: ' + ('from the level column.' if lc else
                                 'a row with a site counts for that site; a row with a country and no site counts for that country; '
                                 'a row with neither counts for the trial. A site copy does not count as the country or trial copy.'),
     ]
if excluded:
    L += ['', f'{excluded} rows were not counted because their status is not final (draft, superseded, in QC and similar).']
if no_docs_sites or no_docs_countries:
    L += ['', '## Sites and countries with no coded documents', '']
    L += [f'- Site {s}: no document with an artifact number at site level' for s in no_docs_sites]
    L += [f'- Country {c}: no document with an artifact number at country level' for c in no_docs_countries]
if skipped:
    L += ['', f'Not checked as not applicable: ' + ', '.join(f"{x['artifact']} {x['artifact_name']}" for x in skipped) + '.']
if gaps:
    place = Counter((g[1], g[2]) for g in gaps)
    L += ['', '## Gaps by place', '', 'Where the most is missing. A site or country far above the others is worth a look first.', '',
          '| Level | Where | Artifacts with nothing filed |', '|---|---|---|']
    L += [f'| {lv} | {wh} | {n} |' for (lv, wh), n in sorted(place.items(), key=lambda kv: (['Trial', 'Country', 'Site'].index(kv[0][0]), -kv[1], kv[0][1]))]
L += ['', f'## Gaps by zone ({len(gaps)} artifact and place pairs)', '']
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
if a.stage in ('startup', 'active', 'dblock'):
    L += ['', 'Close-out artifacts (milestone 09) are checked only for sites passed with --closed-sites, or at stage closed.']
L += ['', f'## Only if the event happened ({len(event)})', '', 'The model ties these to "05 Significant Study Event". Check whether the event (for example an amendment, a safety issue or a new site) happened in this study.', '']
L += sorted({f"- {art['artifact']} {art['artifact_name']} ({level})" for art, level, m in event})
L += ['', f'## No milestone in the model ({len(nomile)})', '', 'Check whether these apply to this study.', '']
L += sorted({f"- {art['artifact']} {art['artifact_name']} ({level})" for art, level in nomile})
if unknown:
    L += ['', f'## Not evaluated: milestone not recognised ({len(unknown)})', '']
    L += sorted({f"- {art['artifact']} {art['artifact_name']} ({level}; {m})" for art, level, m in unknown})
open(f'{a.out}_gaps.md', 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print(f'{len(countries)} countries and {len(sites)} sites. {len(gaps)} gaps ({len({(g[0]["artifact"], g[1]) for g in gaps})} artifacts). Wrote {a.out}_gaps.csv and {a.out}_gaps.md')
