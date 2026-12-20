"""Find E6(R2) wording in an SOP, TMF plan or other text and suggest E6(R3) wording.

Usage:
  python3 scan_terms.py FILE.docx|.txt|.md [--out PREFIX] [--apply] [--author NAME]
  --apply   also write a copy with the 'replace' rules applied ('review' rules are listed but never
            changed automatically):
              .docx       PREFIX_updated.docx, every change a tracked change the owner can accept or reject
              .txt, .md   PREFIX_updated.<ext>
            Sentences that quote or cite a law or guideline (Regulation, Article, CFR, Directive, E6(R2),
            section numbers), or that have a 'review' match, are left unchanged and listed in
            PREFIX_skipped.csv for a person. The original file is never changed.
Word files: the body, tables, headers, footers, footnotes and endnotes are scanned.
Writes PREFIX_terms.csv and prints a summary.
"""
import argparse, csv, datetime as dt, html, pathlib, re, zipfile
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
ap.add_argument('--author', default='E6(R3) Wording Updater', help='name shown on the tracked changes')
a = ap.parse_args()
p = pathlib.Path(a.file)


W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
PART = re.compile(r'word/(document|header\d*|footer\d*|footnotes|endnotes)\.xml$')


def docx_parts(z):
    """The parts of a Word file that hold text: the body first, then headers, footers and notes."""
    names = [n for n in z.namelist() if PART.match(n)]
    return sorted(names, key=lambda n: (n != 'word/document.xml', n))


def paragraphs(path):
    """(where, text) for every paragraph. 'where' is the paragraph number in the body,
    or for example 'header1 2' for the second paragraph of a header."""
    if path.suffix.lower() == '.docx':
        with zipfile.ZipFile(path) as z:
            for name in docx_parts(z):
                root = ET.fromstring(z.read(name))
                label = '' if name == 'word/document.xml' else pathlib.PurePosixPath(name).stem + ' '
                for n, para in enumerate(root.iter(W + 'p'), 1):
                    yield (f'{label}{n}' if label else n), ''.join(t.text or '' for t in para.iter(W + 't'))
    else:
        for n, line in enumerate(path.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
            yield n, line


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
for n, text in paras:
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

CITATION = re.compile(r'(?i)\bregulation\b|\barticle\b|\bart\.\s*\d|\bCFR\b|\bdirective\b|E6\s*\(R2\)|\bsection\s+\d|\bGDPR\b|["“”]')
REVIEW = [r for r in RULES if r['action'] == 'review']
REPLACE = [r for r in RULES if r['action'] == 'replace']


def plan(text, where, skipped):
    """The 'replace' changes for one paragraph as (start, end, new text), sentence by sentence.
    Sentences that cite a law or guideline, or have a 'review' match, are added to skipped instead."""
    edits, pos = [], 0
    for part in re.split(r'((?<=[.!?])\s+)', text):   # sentences, and the spaces between them
        found, taken = [], []
        for r in REPLACE:
            for m in r['rx'].finditer(part):
                if not any(m.start() < e and s < m.end() for s, e in taken):
                    taken.append((m.start(), m.end()))
                    found.append((m.start(), m.end(), keep_case(m.group(0), r['e6r3_wording'])))
        if found:
            found.sort()
            cite = CITATION.search(part)
            # a 'review' match counts only where no 'replace' rule already covers the words
            # ("trial subjects" is rule 6, so the bare-"subjects" review rule does not hold the sentence back)
            review = any(not any(m.start() < e and s < m.end() for s, e in taken) for r in REVIEW for m in r['rx'].finditer(part))
            if cite or review:
                new, last = '', 0
                for s, e, t in found:
                    new += part[last:s] + t; last = e
                skipped.append({'paragraph': where, 'sentence': part.strip(), 'would_become': (new + part[last:]).strip(),
                                'why': 'quotes or cites a law or guideline' if cite else 'has a review match'})
            else:
                edits += [(pos + s, pos + e, t) for s, e, t in found]
        pos += len(part)
    return edits


RUN = re.compile(r'<w:r(?: [^>]*)?>(<w:rPr>.*?</w:rPr>)?<w:t(?: [^>]*)?>([^<]*)</w:t></w:r>', re.S)
TEXT = re.compile(r'<w:t(?: [^>]*)?>([^<]*)</w:t>')
esc = lambda t: t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def track_part(xml, label, skipped, state):
    """One part of a Word file with the 'replace' changes written as tracked changes."""
    stamp = f'w:author="{esc(a.author)}" w:date="{state["date"]}"'

    def run(rpr, text):
        return f'<w:r>{rpr}<w:t xml:space="preserve">{esc(text)}</w:t></w:r>' if text else ''

    def paragraph(mp):
        para = mp.group(0)
        state['n'] += 1
        where = f"{label}{state['n']}" if label else state['n']
        if '<w:t' not in para:
            return para
        if 'w:txbxContent' in para or 'mc:AlternateContent' in para:
            if any(r['rx'].search(html.unescape(''.join(TEXT.findall(para)))) for r in REPLACE):
                skipped.append({'paragraph': where, 'sentence': '(text box or drawing)', 'would_become': '', 'why': 'inside a text box: change by hand'})
            return para
        text = html.unescape(''.join(TEXT.findall(para)))
        edits = plan(text, where, skipped)
        if not edits:
            return para
        # Word often cuts one phrase into several runs with the same formatting: join those first.
        while True:
            joined = re.sub(RUN.pattern + RUN.pattern, lambda m: run(m.group(1) or '', html.unescape(m.group(2) + m.group(4)))
                            if (m.group(1) or '') == (m.group(3) or '') else m.group(0), para, count=0, flags=re.S)
            if joined == para:
                break
            para = joined
        simple = {m.start(2): m for m in RUN.finditer(para)}
        out, last, pos, told = [], 0, 0, set()
        for mt in TEXT.finditer(para):
            t = html.unescape(mt.group(1))
            mine = [(s, e, new) for s, e, new in edits if s < pos + len(t) and e > pos]
            mr = simple.get(mt.start(1))
            inside = para.count('<w:ins ', 0, mt.start()) > para.count('</w:ins>', 0, mt.start())
            ok = [x for x in mine if x[0] >= pos and x[1] <= pos + len(t)] if mr and not inside else []
            for s, e, new in mine:
                if (s, e, new) not in ok and (s, e) not in told:
                    told.add((s, e))
                    skipped.append({'paragraph': where, 'sentence': text[max(0, s - 60): e + 60].strip(), 'would_become': new,
                                    'why': 'the words cross a change of formatting, a link or an earlier tracked change: change by hand'})
            if ok:
                rpr, bits, at = mr.group(1) or '', [], 0
                for s, e, new in ok:
                    s, e = s - pos, e - pos
                    state['id'] += 2
                    bits.append(run(rpr, t[at:s]))
                    bits.append(f'<w:del w:id="{state["id"]}" {stamp}><w:r>{rpr}<w:delText xml:space="preserve">{esc(t[s:e])}</w:delText></w:r></w:del>')
                    bits.append(f'<w:ins w:id="{state["id"] + 1}" {stamp}>{run(rpr, new)}</w:ins>')
                    at = e
                    state['changes'] += 1
                bits.append(run(rpr, t[at:]))
                out.append(para[last:mr.start()] + ''.join(bits))
                last = mr.end()
            pos += len(t)
        return ''.join(out) + para[last:]

    state['n'] = 0
    return re.sub(r'<w:p(?: [^>]*)?>.*?</w:p>', paragraph, xml, flags=re.S)


if a.apply:
    skipped = []
    if p.suffix.lower() == '.docx':
        dest = pathlib.Path(f'{a.out}_updated.docx')
        state = {'id': 900000, 'changes': 0, 'n': 0, 'date': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}
        with zipfile.ZipFile(p) as zin, zipfile.ZipFile(dest, 'w', zipfile.ZIP_DEFLATED) as zout:
            parts = set(docx_parts(zin))
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename in parts:
                    label = '' if item.filename == 'word/document.xml' else pathlib.PurePosixPath(item.filename).stem + ' '
                    data = track_part(data.decode('utf-8'), label, skipped, state).encode('utf-8')
                zout.writestr(item, data)
        print(f'Wrote {dest} with {state["changes"]} tracked changes (author "{a.author}"). The original file is unchanged.')
    else:
        out = []
        for n, text in paras:
            new, last = '', 0
            for s, e, t in plan(text, n, skipped):
                new += text[last:s] + t; last = e
            out.append(new + text[last:])
        dest = pathlib.Path(f'{a.out}_updated{p.suffix}')
        dest.write_text('\n'.join(out) + '\n', encoding='utf-8')
        print('Wrote', dest)
    if skipped:
        with open(f'{a.out}_skipped.csv', 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=['paragraph', 'sentence', 'would_become', 'why'])
            w.writeheader(); w.writerows(skipped)
        print(f'{len(skipped)} places left unchanged for a person to check. Wrote {a.out}_skipped.csv')
