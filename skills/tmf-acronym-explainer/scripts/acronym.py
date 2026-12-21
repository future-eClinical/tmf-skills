"""Explain clinical trial acronyms from the TMFIndex Acronyms A-Z list.

Usage:
  python3 acronym.py DOA SUSAR CRA          look up one or more acronyms
  python3 acronym.py --text notes.txt       find every acronym in a text file and explain the known ones
  python3 acronym.py --all                  print the whole list
"""
import argparse, csv, pathlib, re

REF = pathlib.Path(__file__).resolve().parent.parent / 'references'
with open(REF / 'acronyms.csv', encoding='utf-8') as f:
    TERMS = list(csv.DictReader(f))
with open(REF / 'tmf_reference_model_v3.3.1.csv', encoding='utf-8') as f:
    ART = {r['artifact']: r['artifact_name'] for r in csv.DictReader(f)}


def key(t):
    return re.sub(r'[^a-z0-9+]', '', t.lower())


BY = {}
for t in TERMS:
    BY.setdefault(key(t['acronym']), []).append(t)


def show(t):
    out = f"{t['acronym']}: {t['stands_for']}"
    if t['meaning']:
        out += f"\n  {t['meaning']}"
    if t['filed_in']:
        out += '\n  Filed in: ' + '; '.join(f"{n} {ART.get(n, '?')}" for n in t['filed_in'].split())
    if t['related']:
        out += f"\n  Related: {t['related']}"
    if t.get('learn_more'):
        out += f"\n  Learn more: {t['learn_more']}"
    if t.get('source'):
        out += f"\n  Source: {t['source']}"
    return out


ap = argparse.ArgumentParser()
ap.add_argument('terms', nargs='*')
ap.add_argument('--text')
ap.add_argument('--all', action='store_true')
a = ap.parse_args()
if a.all:
    for t in TERMS:
        print(show(t))
elif a.text:
    text = pathlib.Path(a.text).read_text(encoding='utf-8', errors='replace')
    # 1. Every acronym in the list, as a whole word, longest first (finds eCRF, 1572, TMF RM, EU CTR).
    known, rest = [], text
    for ac in sorted({t['acronym'] for t in TERMS}, key=len, reverse=True):
        pat = r'(?<![A-Za-z0-9])' + re.escape(ac) + r'(?![A-Za-z0-9+])'
        if re.search(pat, rest):
            known.append(ac)
            rest = re.sub(pat, ' ', rest)
    # 2. Other words that look like acronyms, reported as unknown.
    found = sorted(set(re.findall(r'\b(?:[A-Z][A-Za-z0-9+&/-]*[A-Z0-9+]|[A-Z]{2,})\b', rest)), key=str.lower)
    # Not acronyms to explain: country codes, registry and document numbers (NCT01234567, SOP-012).
    SKIP = {'EU', 'UK', 'US', 'USA', 'UAE', 'OK', 'ID', 'II', 'III', 'IV', 'AM', 'PM', 'PDF', 'TBD', 'NA', 'N/A', 'FAQ'}
    unknown = [w for w in found if sum(c.isupper() for c in w) >= 2 and key(w) not in BY
               and w not in SKIP and not re.search(r'\d{3}', w)]
    for ac in sorted(known, key=str.lower):
        hits = BY[key(ac)]
        if len(hits) > 1:
            print(f'{ac} has {len(hits)} meanings; pick the one that fits the text:')
        for t in hits:
            print(show(t))
    print('\nNot in the list (explain from context or ask):', ', '.join(unknown) or 'none')
else:
    for w in a.terms:
        hits = BY.get(key(w))
        if not hits:
            print(f'{w}: not in the list')
            continue
        if len(hits) > 1:
            print(f'{w} has {len(hits)} meanings; pick the one that fits the context, or ask:')
        for t in hits:
            print(show(t))
