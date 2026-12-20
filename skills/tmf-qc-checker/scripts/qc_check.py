"""QC check of a TMF document list or eTMF export against the TMF Reference Model v3.3.1.

Usage:
  python3 qc_check.py EXPORT.xlsx|csv [--sheet NAME] [--out PREFIX] [--monthfirst] [--today YYYY-MM-DD]
  Column overrides: --num-col --doc-col --date-col --site-col --country-col --status-col --version-col --filed-col
Writes PREFIX_issues.csv (one line per issue) and PREFIX_report.md (summary).
"""
import argparse, csv, datetime as dt, re
from collections import Counter, defaultdict
import pathlib as _pl, sys as _sys
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))  # so 'python3 -I' finds tmf_lookup
from tmf_lookup import Matcher, confidence, read_table, find_column, norm_num, tokens, site_key

ap = argparse.ArgumentParser()
ap.add_argument('export')
ap.add_argument('--sheet')
ap.add_argument('--out', default='qc')
ap.add_argument('--monthfirst', action='store_true', help='read 03/04/2026 as 4 March (US style)')
ap.add_argument('--dayfirst', action='store_true', help='read 03/04/2026 as 3 April even if some dates look month-first')
ap.add_argument('--today')
for c in ('num', 'doc', 'date', 'site', 'country', 'status', 'version', 'filed', 'name', 'id'):
    ap.add_argument(f'--{c}-col')
a = ap.parse_args()

rows = read_table(a.export, a.sheet)
if not rows:
    raise SystemExit('No rows found.')
head = list(rows[0])
col = {
    'num': a.num_col or find_column(head, 'artifact #', 'artifact number', 'artifact no', 'artifact id', 'artifact code', 'tmf ref', 'ref model', 'artifact'),
    'name': a.name_col or find_column(head, 'artifact name', 'artifact type', 'document type'),
    'doc': a.doc_col or find_column(head, 'document name', 'document title', 'file name', 'filename', 'title', 'name', 'description'),
    'date': a.date_col or find_column(head, 'document date', 'doc date', 'effective date', 'signature date', 'dated', 'date'),
    'site': a.site_col or find_column(head, 'site', 'investigator'),
    'country': a.country_col or find_column(head, 'country', 'region'),
    'status': a.status_col or find_column(head, 'status', 'state', 'lifecycle'),
    'version': a.version_col or find_column(head, 'version', 'ver'),
    'filed': a.filed_col or find_column(head, 'upload', 'filed', 'created', 'received', 'added'),
    'id': a.id_col or find_column(head, 'doc id', 'document id', 'document number', 'document no', 'doc number', 'uid', 'record id'),
}
NOT_DOC_DATE = re.compile(r'(?i)upload|created|filed|received|expir|added|modified|review')
date_warning = ''
if col['date'] and not a.date_col and NOT_DOC_DATE.search(col['date']):
    date_warning = (f"No document-date column found (\"{col['date']}\" is not a document date). "
                    'Date checks were not run; pass --date-col if the export has one.')
    col['date'] = None
if col['name'] == col['num']:
    col['name'] = None
if col['doc'] in (col['num'], col['name']):
    col['doc'] = find_column([h for h in head if h not in (col['num'], col['name'])], 'name', 'title', 'file', 'description')
if col['filed'] and col['filed'] == col['date']:
    col['filed'] = None
print('Columns used:', ', '.join(f'{k}={v!r}' for k, v in col.items() if v))
if not col['num']:
    print('No artifact number column found: pass --num-col. Checks that need it are skipped.')

if date_warning:
    print(date_warning)
today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()


def century(y):
    """Two-digit years: up to next year's two digits is 20xx, anything later is 19xx."""
    if y >= 100:
        return y
    return 2000 + y if y <= today.year % 100 + 1 else 1900 + y


TIME = re.compile(r'(?i)(?:[ T]+\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?\s*(?:[ap]m)?\s*(?:z|utc|gmt|[+-]\d{2}:?\d{2})?)\s*$')


def strip_time(s):
    """'20/03/2026 14:22' or '2026-03-20T10:00:00Z' without the time of day."""
    return TIME.sub('', s.strip())


def day_order(values):
    """Look at all dd/mm or mm/dd dates in the date columns and decide which way round they are."""
    first = second = False
    for v in values:
        m = re.match(r'\s*(\d{1,2})[/.\-](\d{1,2})[/.\-]\d{2,4}\s*$', strip_time(v or ''))
        if m:
            first |= int(m.group(1)) > 12
            second |= int(m.group(2)) > 12
    if first and second:
        return 'mixed'
    if second:
        return 'monthfirst'
    if first:
        return 'dayfirst'
    return 'unknown'
MON = {m: i for i, m in enumerate(['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'], 1)}


def parse_date(s):
    s = strip_time(s or '')
    if not s:
        return None, ''
    m = re.match(r'(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$', s) or re.match(r'((?:19|20)\d{2})(\d{2})(\d{2})$', s)
    try:
        if m:
            return dt.date(*map(int, m.groups())), ''
        m = re.match(r'([A-Za-z]{3})[A-Za-z]*\.?[-/ ](\d{1,2})(?:st|nd|rd|th)?,?[-/ ](\d{2,4})$', s)   # January 5, 2026
        if m:
            return dt.date(century(int(m.group(3))), MON[m.group(1).lower()], int(m.group(2))), ''
        m = re.match(r'(\d{1,2})[-/ .]([A-Za-z]{3})[A-Za-z]*[-/ .](\d{2,4})$', s)
        if m:
            y = century(int(m.group(3)))
            return dt.date(y, MON[m.group(2).lower()], int(m.group(1))), ''
        m = re.match(r'(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2,4})$', s)
        if m:
            x, y_, yr = int(m.group(1)), int(m.group(2)), century(int(m.group(3)))
            d, mo = (y_, x) if MONTHFIRST else (x, y_)
            return dt.date(yr, mo, d), ''
        if re.fullmatch(r'\d{5}(\.0)?', s):   # Excel serial number
            return dt.date(1899, 12, 30) + dt.timedelta(days=int(float(s))), ''
    except (ValueError, KeyError):
        return None, 'not a real date'
    if (re.fullmatch(r'(?i)(unk|un|uk|n/?a|tbd|-+)', s) or re.search(r'(?i)\bUN[KK]\b|\bXX\b', s)
            or re.fullmatch(r'(?i)[a-z]{3,9}\.?[-/ ]\d{2,4}|\d{4}[-/]\d{1,2}|\d{1,2}[-/]\d{4}|\d{4}', s)):   # Jun 2026, 2026-06, 2026
        return None, 'unknown or partial date'
    return None, 'date format not recognised'


dates_seen = [(r.get(col[k]) or '') for r in rows for k in ('date', 'filed') if col[k]]
order = day_order(dates_seen)
# Month-first when asked for, or when the dates themselves show it (01/13/2026 and never 13/01/2026).
MONTHFIRST = a.monthfirst or (order == 'monthfirst' and not a.dayfirst)
order_note = ''
if order == 'mixed':
    order_note = 'The date columns mix day-first and month-first dates (both 13/01 and 01/13 style). Check them by hand; dates were read ' + ('month-first.' if MONTHFIRST else 'day-first.')
elif order == 'monthfirst' and not a.monthfirst and not a.dayfirst:
    order_note = 'Dates were read month-first (US style), because some only make sense that way (like 01/13/2026) and none only make sense day-first. Pass --dayfirst if that is wrong.'
elif order == 'monthfirst' and a.dayfirst:
    order_note = 'Some dates only make sense month-first (like 01/13/2026), but --dayfirst was given. Check the option.'
elif order == 'dayfirst' and a.monthfirst:
    order_note = 'Some dates only make sense day-first (like 13/01/2026), but --monthfirst was given. Check the option.'
elif order == 'unknown' and any(re.match(r'\s*\d{1,2}[/.\-]\d{1,2}[/.\-]\d{2,4}\s*$', strip_time(v)) for v in dates_seen):
    order_note = 'Dates such as 03/04/2026 are ambiguous; they were read ' + ('month-first (4 March is 03/04).' if MONTHFIRST else 'day-first (3 April is 03/04).') + ' Confirm with the person.'
if order_note:
    print('Dates:', order_note)

m = Matcher()
issues = []


def add(i, r, kind, sev, text):
    issues.append({'row': r.get('_sheet_row', i), 'doc_id': (r.get(col['id']) or '') if col['id'] else '', 'document': (r.get(col['doc']) or '') if col['doc'] else '', 'artifact': (r.get(col['num']) or '') if col['num'] else '',
                   'check': kind, 'severity': sev, 'detail': text})


seen = defaultdict(list)
for i, r in enumerate(rows, 1):
    get = lambda k: (r.get(col[k]) or '').strip() if col[k] else ''
    raw, doc = get('num'), get('doc')
    num = norm_num(raw)
    art = m.by_num.get(num) if num else None
    # 1 artifact
    if col['num']:
        if not raw:
            add(i, r, 'Artifact missing', 'High', 'No artifact number')
        elif not num:
            add(i, r, 'Artifact format', 'Medium', f'"{raw}" is not in the model format (zone.section.artifact)')
        elif not art:
            add(i, r, 'Artifact not in model', 'Medium', f'{num} is not an artifact in v3.3.1 (may be a company-specific artifact)')
    # 2 filed in the wrong artifact?
    text = ' '.join(x for x in (doc, get('name')) if x)
    if art and doc:
        allres = m.search(doc, 250)
        res = allres[:3]
        cf = confidence(res, doc)
        own = next((x['score'] for x in allres if x['artifact'] == num), 0)
        if res and cf in ('high', 'medium') and res[0]['score'] >= 2.5 and own < res[0]['score'] - 0.5:
            add(i, r, 'Possible misfile', 'High' if cf == 'high' else 'Medium', f"Filed in {num} {art['artifact_name']}; the document name points to {res[0]['artifact']} {res[0]['artifact_name']} (matched \"{res[0]['matched_text']}\")")
    if art and get('name'):
        nt, mt = set(tokens(get('name'))), set(tokens(art['artifact_name']))
        if nt and not nt & mt and not any(set(tokens(x)) <= nt for x in art['sub_artifacts'].split(';') if x.strip()):
            add(i, r, 'Artifact name and number disagree', 'Medium', f"Artifact name \"{get('name')}\" but {num} is {art['artifact_name']} in v3.3.1")
    # 3 dates
    if col['date']:
        d, why = parse_date(get('date'))
        if not get('date'):
            add(i, r, 'Date missing', 'High', f"No document date{' (dating convention: ' + art['dating_convention'] + ')' if art and art['dating_convention'] else ''}")
        elif not d:
            add(i, r, 'Date not valid', 'Medium', f'"{get("date")}": {why}')
        else:
            effective = bool(art and art['dating_convention'] == 'Effective Date')
            if d > today:
                if effective:
                    add(i, r, 'Date in the future', 'Low', f'{d.isoformat()} is after {today.isoformat()}; the model dates {num} by Effective Date, so check it is the intended effective date')
                else:
                    add(i, r, 'Date in the future', 'High', f'{d.isoformat()} is after {today.isoformat()}')
            if d.year < 1990:
                add(i, r, 'Date implausible', 'Medium', f'{d.isoformat()} looks wrong')
            f, _ = parse_date(get('filed'))
            if f and d > f + dt.timedelta(days=1) and not effective:   # one day's grace for time zones
                add(i, r, 'Dated after filing', 'Medium', f'Document date {d.isoformat()} is after the filing date {f.isoformat()}')
    # 4 level
    if art:
        site, country = get('site'), get('country')
        only_site = art['site_level'] and not art['trial_level'] and not art['country_level']
        if col['site'] and only_site and not site:
            add(i, r, 'Site missing', 'Medium', f"{num} is a site-level artifact but no site is given")
        if col['site'] and site and not art['site_level']:
            add(i, r, 'Level', 'Low', f"{num} is not a site-level artifact in the model but a site is given ({art['trial_level'] and 'Trial' or ''} {art['country_level'] and 'Country' or ''})".replace('  ', ' '))
        if col['country'] and art['country_level'] and not art['trial_level'] and not art['site_level'] and not country:
            add(i, r, 'Country missing', 'Medium', f'{num} is a country-level artifact but no country is given')
    # 5 status
    st = get('status').lower()
    if st and re.search(r'draft|in progress|pending|awaiting|in review|under review|in qc|qc fail|rejected|returned|quer(y|ied)|unclassified|indexing', st):
        add(i, r, 'Status not final', 'Medium', f'Status is "{get("status")}"')
    # 6 version or draft words in the name
    if doc and re.search(r'(?i)\b(draft|track(ed)? changes|copy of|do not use)\b', doc) and not re.search(r'(?i)certified', doc):
        add(i, r, 'Name suggests a draft or working copy', 'Low', 'The document name says draft, tracked changes, copy or do not use')
    key = (re.sub(r'[^a-z0-9]', '', doc.lower()), num or raw, site_key(get('site')).lower(), strip_time(get('date')), get('version'))
    if doc:
        seen[key].append(i)

for key, idx in seen.items():
    if len(idx) > 1:
        for i in idx:
            add(i, rows[i - 1], 'Possible duplicate', 'Medium', 'Same name, artifact, site, date and version as row(s) ' + ', '.join(str(rows[x - 1].get('_sheet_row', x)) for x in idx if x != i))

issues.sort(key=lambda x: (x['row'], x['check']))
fields = ['row', 'doc_id', 'document', 'artifact', 'check', 'severity', 'detail']
with open(f'{a.out}_issues.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(issues)
by = Counter(x['check'] for x in issues)
sev = Counter(x['severity'] for x in issues)
bad_rows = len({x['row'] for x in issues})
L = ['# TMF QC report', '', f'File: {a.export}. {len(rows)} rows checked on {today.isoformat()} against the TMF Reference Model v3.3.1.', '',
     f'{bad_rows} rows ({bad_rows * 100 // max(1, len(rows))}%) have at least one issue. High: {sev["High"]}, Medium: {sev["Medium"]}, Low: {sev["Low"]}.',
     'Row numbers are the rows as they appear in the spreadsheet. This is a first pass for a person to review, not the QC record.', '']
L += [f'**Dates:** {x}' for x in (date_warning, order_note) if x]
L += ['',
     '## Issues by check', '']
L += [f'- {k}: {v}' for k, v in by.most_common()] or ['- None found']
L += ['', '## First 50 high-severity issues', '']
L += [f"- Row {x['row']}: {x['check']}. {x['detail']}" for x in [x for x in issues if x['severity'] == 'High'][:50]] or ['- None']
L += ['', 'Checks not possible without a column: ' + (', '.join(k for k, v in col.items() if not v) or 'none'), '']
open(f'{a.out}_report.md', 'w', encoding='utf-8').write('\n'.join(L))
print(f'{len(rows)} rows, {len(issues)} issues on {bad_rows} rows. Wrote {a.out}_issues.csv and {a.out}_report.md')
