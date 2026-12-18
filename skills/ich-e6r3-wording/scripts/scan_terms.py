"""Find E6(R2) wording in an SOP, TMF plan or other text and suggest E6(R3) wording.

Usage:
  python3 scan_terms.py FILE.docx|.txt|.md [--out PREFIX] [--apply]
  --apply   for .txt/.md only: also write PREFIX_updated.<ext> with the 'replace' rules applied
            ('review' rules are listed but never changed automatically). Sentences that quote or cite
            a law or guideline (Regulation, Article, CFR, Directive, E6(R2), section numbers), or that
            have a 'review' match, are left unchanged and listed in PREFIX_skipped.csv for a person.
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
    CITATION = re.compile(r'(?i)\bregulation\b|\barticle\b|\bart\.\s*\d|\bCFR\b|\bdirective\b|E6\s*\(R2\)|\bsection\s+\d|\bGDPR\b|["“”]')
    review = [r for r in RULES if r['action'] == 'review']
    out, skipped = [], []
    for n, text in enumerate(paras, 1):
        parts = re.split(r'(?<=[.!?])(\s+)', text)   # sentences, keeping the spaces between them
        for k in range(0, len(parts), 2):
            sent = parts[k]
            changed = sent
            for r in RULES:
                if r['action'] == 'replace':
                    changed = r['rx'].sub(lambda m, r=r: keep_case(m.group(0), r['e6r3_wording']), changed)
            if changed != sent and (CITATION.search(sent) or any(r['rx'].search(sent) for r in review)):
                skipped.append({'paragraph': n, 'sentence': sent.strip(), 'would_become': changed.strip(),
                                'why': 'quotes or cites a law or guideline' if CITATION.search(sent) else 'has a review match'})
                continue
            parts[k] = changed
        out.append(''.join(parts))
    dest = pathlib.Path(f'{a.out}_updated{p.suffix}')
    dest.write_text('\n'.join(out) + '\n', encoding='utf-8')
    print('Wrote', dest)
    if skipped:
        with open(f'{a.out}_skipped.csv', 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=['paragraph', 'sentence', 'would_become', 'why'])
            w.writeheader(); w.writerows(skipped)
        print(f'{len(skipped)} sentences left unchanged for a person to check. Wrote {a.out}_skipped.csv')
