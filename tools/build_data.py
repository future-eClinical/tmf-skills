"""Build the shared reference files for every skill from TMFIndex's data.

Usage: python3 -I tools/build_data.py MODEL.json SHEETS.json ACRONYMS.json
  MODEL.json     TMF Reference Model v3.3.1 as JSON (TMFIndex v2-source/data/profiles/tmf-rm-3-3-1.json)
  SHEETS.json    TMFIndex Record Finder rows (the SHEETS list from the site)
  ACRONYMS.json  TMFIndex Acronyms A-Z (the ACR object from the site)
Writes tools/data/*.csv; tools/sync.py copies them into each skill.
"""
import csv, json, pathlib, sys

out = pathlib.Path(__file__).resolve().parent / 'data'
out.mkdir(exist_ok=True)
model, sheets, acr = (json.load(open(p, encoding='utf-8')) for p in sys.argv[1:4])

def clean(t):
    return ' '.join((t or '').split())

def lines(t):
    return '; '.join(x.strip() for x in (t or '').splitlines() if x.strip())

def milestone(t):
    t = clean(t)
    return t.replace('#2 ', '02 ')

rows = []
for a in model['artifacts']:
    v = a['v']
    rows.append({
        'zone': v['zone_n'], 'zone_name': clean(v['zone']),
        'section': v['sec_n'], 'section_name': clean(v['sec']),
        'artifact': v['num'], 'artifact_name': clean(v['name']),
        'core_or_recommended': clean(v['cls']),
        'trial_level': 'Y' if v['l_trial'].strip() else '',
        'country_level': 'Y' if v['l_country'].strip() else '',
        'site_level': 'Y' if v['l_site'].strip() else '',
        'trial_milestone': milestone(v['m_trial']),
        'country_milestone': milestone(v['m_country']),
        'site_milestone': milestone(v['m_site']),
        'dating_convention': clean(v['dating']),
        'sponsor_document': 'Y' if v['sp_nd'].strip().upper() == 'X' else '',
        'investigator_document': 'Y' if v['inv_nd'].strip().upper() == 'X' else '',
        'ich_e6_r2_ref': clean(v['ich']),
        'sub_artifacts': lines(v['subs']),
        'definition': clean(v['definition']),
    })
with open(out / 'tmf_reference_model_v3.3.1.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

nums = {r['artifact'] for r in rows}
rf = []
for sh in sheets:
    for r in sh['rows']:
        if r['num'] not in nums:
            sys.exit(f"Record Finder row points at unknown artifact {r['num']}")
        rf.append({'everyday_name': clean(r['doc']), 'also_called': clean(r.get('aka')),
                   'artifact': r['num'], 'sub_artifact': clean(r.get('sub')),
                   'how_sure': r.get('sure', ''), 'why': clean(r.get('why')), 'topic': sh['name']})
with open(out / 'record_finder.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rf[0])); w.writeheader(); w.writerows(rf)

ac = []
for t in acr['terms']:
    for n in t['tmf']:
        if n not in nums:
            sys.exit(f"Acronym {t['a']} points at unknown artifact {n}")
    ac.append({'acronym': t['a'], 'stands_for': clean(t['f']), 'category': t['c'],
               'meaning': clean(t['d']), 'filed_in': ' '.join(t['tmf']), 'related': ', '.join(t['rel']),
               'learn_more': (f"How AI Works chapter: {acr['hw'][t['hw']]} (https://future-eclinical.github.io/how-ai-works/)" if t.get('hw') in acr.get('hw', {}) else ''),
               'source': (f"{t['src'][1]}: {t['src'][0]} (checked {t['src'][2]})" if t.get('src') else '')})
for t in acr.get('elsewhere', []):
    ac.append({'acronym': t['a'], 'stands_for': clean(t['f']), 'category': 'Other', 'meaning': '',
               'filed_in': '', 'related': '', 'learn_more': '', 'source': ''})
with open(out / 'acronyms.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(ac[0])); w.writeheader(); w.writerows(ac)
print(len(rows), 'artifacts,', len(rf), 'Record Finder rows,', len(acr['terms']), 'acronyms with meanings and', len(ac) - len(acr['terms']), 'spelled out only')

# Corrections from the expert review, kept until TMFIndex has the same fixes.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import data_fixes  # noqa: E402
data_fixes.apply_all()
print('Applied the corrections in tools/data_fixes.py')
