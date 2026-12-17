"""Find E6(R2) wording in an SOP, TMF plan or other text and suggest E6(R3) wording.

Usage:
  python3 scan_terms.py FILE.docx|.txt|.md [--out PREFIX] [--apply]
  --apply   for .txt/.md only: also write PREFIX_updated.<ext> with the 'replace' rules applied
            ('review' rules are listed but never changed automatically)
Writes PREFIX_terms.csv and prints a summary.
"""
import argparse, csv, pathlib, re, zipfile
from xml.etree import ElementTree as ET

here = pathlib.Path(__file__).resolve().parent.parent
RULES = []
with open(here / 'references' / 'term_map.csv', encoding='utf-8') as f:
    for r in csv.DictReader(f):
        r['rx'] = re.compile(r['pattern'], re.I)
        RULES.append(r)

ap = argparse.ArgumentParser()
ap.add_argument('file')
ap.add_argument('--out', default='e6r3')
ap.add_argument('--apply', action='store_true')
a = ap.parse_args()
p = pathlib.Path(a.file)


def paragraphs(path):
    if path.suffix.lower() == '.docx':
        W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
        with zipfile.ZipFile(path) as z:
            root = ET.fromstring(z.read('word/document.xml'))
        for para in root.iter(W + 'p'):
            yield ''.join(t.text or '' for t in para.iter(W + 't'))
    else:
        yield from path.read_text(encoding='utf-8', errors='replace').splitlines()


SMALL = {'a', 'an', 'and', 'for', 'of', 'the', 'to', 'in', 'on', 'or'}


def keep_case(src, new):
    """Copy plural and capitals from the text found onto the suggestion."""
    if src.lower().endswith('s') and not src.lower().endswith("'s") and not new.endswith(('s', ')')):
        new += 's'
    if src.isupper() and len(src) > 3:
        return new.upper()
    words = [w for w in src.split() if w.lower() not in SMALL]
    if len(words) > 1 and all(w[:1].isupper() for w in words):
        return ' '.join(w if w.lower() in SMALL and i else w[:1].upper() + w[1:] for i, w in enumerate(new.split()))
    if src[:1].isupper():
        return new[:1].upper() + new[1:]
    return new


hits = []
paras = list(paragraphs(p))
for n, text in enumerate(paras, 1):
    taken = []
    for r in RULES:
        for m in r['rx'].finditer(text):
            if any(m.start() < e and s < m.end() for s, e in taken):
                continue        # a longer rule already matched here
            taken.append((m.start(), m.end()))
            ctx = text[max(0, m.start() - 50): m.end() + 50].replace('\n', ' ')
            hits.append({'paragraph': n, 'found': m.group(0), 'suggest': keep_case(m.group(0), r['e6r3_wording']),
                         'action': r['action'], 'rule': r['id'], 'context': ctx.strip(), 'note': r['note']})

with open(f'{a.out}_terms.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['paragraph', 'found', 'suggest', 'action', 'rule', 'context', 'note'])
    w.writeheader(); w.writerows(hits)
rep = sum(h['action'] == 'replace' for h in hits)
print(f'{len(paras)} paragraphs, {len(hits)} matches: {rep} to replace, {len(hits) - rep} to review. Wrote {a.out}_terms.csv')

if a.apply:
    if p.suffix.lower() == '.docx':
        raise SystemExit('--apply works on .txt and .md only. For Word files, make the changes with tracked changes.')
    out = []
    for text in paras:
        for r in RULES:
            if r['action'] == 'replace':
                text = r['rx'].sub(lambda m, r=r: keep_case(m.group(0), r['e6r3_wording']), text)
        out.append(text)
    dest = pathlib.Path(f'{a.out}_updated{p.suffix}')
    dest.write_text('\n'.join(out) + '\n', encoding='utf-8')
    print('Wrote', dest)
