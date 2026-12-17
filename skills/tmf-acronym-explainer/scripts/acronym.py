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
    found = sorted(set(re.findall(r'\b(?:[A-Z][A-Za-z0-9+&/-]*[A-Z0-9+]|[A-Z]{2,})\b', text)), key=str.lower)
    found = [w for w in found if sum(c.isupper() for c in w) >= 2]
    found = [w + '+' if w + '+' in text and key(w + '+') in BY else w for w in found]
    known = [w for w in found if key(w) in BY]
    unknown = [w for w in found if key(w) not in BY]
    for w in known:
        for t in BY[key(w)]:
            print(show(t))
    print('\nNot in the list (explain from context or ask):', ', '.join(unknown) or 'none')
else:
    for w in a.terms:
        hits = BY.get(key(w))
        print(show(hits[0]) if hits else f'{w}: not in the list')
