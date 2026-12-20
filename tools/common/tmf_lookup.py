"""Shared lookup helpers for the TMF skills.

Loads the TMF Reference Model v3.3.1 artifact list and the TMFIndex Record Finder
(everyday names) from ../references, and finds the artifacts a document name or
description most likely belongs to. Standard library only.

This file is copied into every skill's scripts/ folder by tools/sync.py.
Edit it in tools/common/, never in a skill folder.
"""
import csv
import math
import pathlib
import re
from collections import Counter

REF = pathlib.Path(__file__).resolve().parent.parent / 'references'
MODEL_CSV = REF / 'tmf_reference_model_v3.3.1.csv'
FINDER_CSV = REF / 'record_finder.csv'

# Abbreviations that turn up in TMF file names. Expanded before matching.
ABBR = {
    'siv': 'site initiation visit', 'imv': 'interim monitoring visit', 'cov': 'close out visit',
    'rmv': 'remote monitoring visit', 'psv': 'pre study site visit', 'pssv': 'site selection visit',
    'ssv': 'site selection visit', 'mvr': 'monitoring visit report', 'fu': 'follow up',
    'ful': 'follow up letter', 'conf': 'confirmation', 'ltr': 'letter', 'rpt': 'report',
    'doa': 'delegation of authority log', 'dol': 'delegation log', 'icf': 'informed consent form',
    'ib': 'investigator brochure', 'cv': 'curriculum vitae', 'cta': 'cta',
    'pi': 'principal investigator', 'subi': 'sub investigator', 'irb': 'irb iec', 'iec': 'irb iec', 'approval': 'approval decision', 'ec': 'ethics committee', 'erb': 'ethics committee',
    'ae': 'adverse event', 'sae': 'serious adverse event', 'susar': 'susar',
    'dsur': 'development safety update report', 'crf': 'case report form', 'ecrf': 'case report form',
    'sdv': 'source data verification', 'capa': 'corrective preventive action',
    'ip': 'investigational product', 'imp': 'investigational medicinal product',
    'tmf': 'trial master file', 'sap': 'statistical analysis plan', 'sop': 'standard operating procedure',
    'csr': 'clinical study report', 'dmc': 'data monitoring committee', 'idmc': 'data monitoring committee',
    'dsmb': 'data monitoring committee', 'gcp': 'gcp training', 'fda1572': 'form fda 1572',
    '1572': 'form fda 1572', 'fdf': 'financial disclosure form', 'cda': 'confidentiality agreement',
    'nda': 'confidentiality agreement', 'msa': 'master services agreement', 'sow': 'scope of work contract',
    'ra': 'regulatory authority', 'ca': 'competent authority', 'mp': 'monitoring plan',
    'dmp': 'data management plan', 'irt': 'irt', 'iwrs': 'irt', 'ivrs': 'irt',
    'lab': 'laboratory', 'nr': 'normal ranges', 'temp': 'temperature', 'qa': 'quality assurance',
    'pd': 'protocol deviation', 'tor': 'transfer of obligations',
    'sub': 'subject', 'pt': 'participant', 'recr': 'recruitment', 'ins': 'insurance',
    'hrec': 'ethics committee', 'subinvestigator': 'subinvestigator',
    'med': 'medical', 'lic': 'license', 'dbl': 'database lock', 'qol': 'quality of life questionnaire',
    'pis': 'subject information sheet', 'smpc': 'summary of product characteristics', 'spc': 'summary of product characteristics',
    'coa': 'certificate of analysis', 'cod': 'certificate of destruction', 'tlf': 'tables listings figures',
    'uat': 'user acceptance testing', 'edc': 'edc', 'pv': 'pharmacovigilance', 'smp': 'safety management plan',
    'sdr': 'source data review', 'isf': 'investigator site file', 'ntf': 'note to file', 'kom': 'kick off meeting',
    'im': 'investigators meeting', 'qp': 'qualified person', 'gmp': 'gmp', 'mou': 'agreement',
    'patient': 'subject', 'participant': 'subject',
}
# British and other spellings, rewritten to the model's spelling before matching.
SPELL = {
    'licence': 'license', 'licences': 'licenses', 'licensure': 'license', 'enrolment': 'enrollment', 'programme': 'program',
    'randomisation': 'randomization', 'authorisation': 'authorization', 'labelling': 'labeling', 'relabelling': 'relabeling',
    'unblinded': 'unblinding', 'followup': 'follow up', 'closeout': 'close out', 'kickoff': 'kick off',
    'signoff': 'sign off', 'greenlight': 'green light', 'acknowledgment': 'acknowledgement', 'ack': 'acknowledgement',
    'advert': 'advertisement', 'adverts': 'advertisement', 'ad': 'advertisement', 'ads': 'advertisement', 'poster': 'advertisement', 'cvs': 'cv', 'organisation': 'organization', 'standardisation': 'standardization',
    'cert': 'certificate', 'certs': 'certificate', 'certification': 'certificate', 'accreditation': 'certificate accreditation',
}
# Abbreviations with more than one common meaning. A result that relies on one
# of them is never given high confidence, and the note is shown with it.
AMBIGUOUS = {
    'cta': 'CTA can mean the clinical trial agreement with the site (05.02.12) or the clinical trial application to a regulator (03.01.01).',
    'pd': 'PD can mean protocol deviation (05.04.06) or pharmacodynamics (lab and sample records).',
    'ppd': 'PPD can mean protocol deviation or a company name; check what is meant.',
    'ca': 'CA can mean competent authority, Canada or a confidentiality agreement.',
    'ra': 'RA can mean regulatory authority or regulatory affairs.',
    'sub': 'Sub can mean subject (participant) or sub-investigator.',
}
# Words that say which part of the TMF a document belongs to. When one of these
# is in the name, matching artifacts in that place get a small boost.
SAFETY = {'susar', 'susars', 'cioms', 'safety', 'dsur', 'expedited', 'sae', 'saes'}
ETHICS = {'ethics', 'ec', 'irb', 'iec', 'rec', 'hrec', 'erb'}
REGULATOR = {'fda', 'mhra', 'ctis', 'authority', 'competent', 'ra', 'regulator', 'regulatory', 'ind',
             'bfarm', 'ansm', 'aemps', 'aifa', 'pmda', 'tga', 'emea', 'eudravigilance'}
THIRD_PARTY = {'vendor', 'vendors', 'cro', 'supplier', 'provider', 'lab', 'laboratory', 'msa', 'sow'}
# Words that name the kind of document. A name that says "certificate" should not land on a "manual".
DOC_TYPES = {'report', 'letter', 'log', 'plan', 'manual', 'certificate', 'form', 'list', 'agreement', 'minute', 'agenda',
             'presentation', 'sheet', 'checklist', 'tracker', 'questionnaire', 'template', 'charter', 'license', 'invoice',
             'label', 'specification', 'guideline', 'submission', 'notification', 'approval', 'decision'}
SAME_TYPE = [{'log', 'sheet', 'tracker', 'list'}, {'approval', 'decision'}, {'agreement', 'contract'},
             {'presentation', 'slide', 'material'}, {'guideline', 'requirement', 'instruction', 'manual'},
             {'certificate', 'license', 'accreditation'}, {'form', 'report'}, {'submission', 'notification', 'letter'}]
WHO = ETHICS | REGULATOR   # who a document went to: picks the zone, says little about the document type
GENERIC_NAMES = {'Relevant Communications', 'Filenote', 'Tracking Information', 'Meeting Material'}
CONTEXT = [  # (when the name's words..., boost artifacts where..., by)
    (lambda w: w & ETHICS and 'approved' not in w, lambda r: r['zone'] == '04', 1.2),   # 'EC approved ICF' is the ICF itself
    (lambda w: w & ETHICS and w & SAFETY, lambda r: r['artifact'] == '04.03.01', 1.5),
    (lambda w: w & REGULATOR and 'approved' not in w, lambda r: r['zone'] == '03', 1.0),
    (lambda w: w & REGULATOR and w & SAFETY, lambda r: r['artifact'] == '03.03.01', 1.0),
    (lambda w: w & {'investigator', 'investigators', 'sites', 'dear'} and w & SAFETY, lambda r: r['artifact'] == '05.04.09', 1.0),
    (lambda w: w & {'cra', 'ctm', 'monitor', 'monitors', 'sponsor', 'cro', 'team'}, lambda r: r['artifact'] == '01.04.04', 1.0),
    (lambda w: w & {'signed', 'contract', 'budget', 'executed', 'agreement'} and not w & THIRD_PARTY, lambda r: r['artifact'] == '05.02.12', 0.8),
    (lambda w: w & THIRD_PARTY and w & {'contract', 'agreement', 'budget', 'order', 'msa', 'sow'}, lambda r: r['artifact'] == '09.02.03', 1.2),
    (lambda w: w & {'payment', 'payments', 'invoice', 'invoices'} and w & {'site', 'investigator', 'payment', 'payments'}, lambda r: r['artifact'] == '05.04.07', 1.2),
    (lambda w: 'attendance' in w and w & {'siv', 'initiation', 'training'}, lambda r: r['artifact'] == '05.03.03', 1.2),
    (lambda w: w & {'access', 'account', 'accounts'} and w & {'edc', 'ecrf', 'crf'}, lambda r: r['artifact'] == '10.04.01', 1.2),
    (lambda w: 'site' in w, lambda r: r['zone'] == '05' and r['artifact_name'] in GENERIC_NAMES, 1.0),
]
LEVEL_WORDS = {'site': 'site_level', 'country': 'country_level', 'trial': 'trial_level', 'study': 'trial_level'}


def raw_words(text):
    t = re.sub(r'(?<=[a-z]{2})(?=[A-Z])', ' ', text or '')
    return set(re.split(r'[^a-z0-9]+', t.lower())) - {''}


def ambiguity_notes(text):
    """Notes for every ambiguous abbreviation in a name or phrase."""
    return [AMBIGUOUS[w] for w in sorted(raw_words(prepare(text))) if w in AMBIGUOUS]


def prepare(text):
    """Rewrite a few multi-word abbreviations before splitting into words."""
    t = text or ''
    t = re.sub(r'(?i)\bpk\s*[/&-]\s*pd\b', 'pharmacokinetic pharmacodynamic', t)
    t = re.sub(r'(?i)\bsub[- ]?(?:i|investigators?)\b', 'subinvestigator', t)
    t = re.sub(r'(?i)\b(?:end of (?:the )?(?:trial|study)|early termination)\b', 'termination', t)
    return t
# Words in file names that say nothing about the document type.
NOISE = {
    'final', 'draft', 'signed', 'sign', 'scan', 'scanned', 'copy', 'v', 'ver', 'version', 'rev',
    'pdf', 'doc', 'docx', 'xls', 'xlsx', 'msg', 'eml', 'jpg', 'png', 'tif', 'the', 'of', 'and',
    'for', 'or', 'to', 'a', 'an', 'in', 'on', 'with', 'site', 'study', 'trial', 'redacted', 'clean',
    'tracked', 'en', 'eng', 'english', 'fully', 'executed', 'fe', 'wet', 'ink', 'es', 'esign',
    'docusign', 'certified', 'approved', 'jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug',
    'sep', 'oct', 'nov', 'dec', 'dr', 'mr', 'mrs', 'ms', 'prof',
}


def tokens(text, expand=True):
    """Lower-case words from a file name or phrase, with abbreviations expanded."""
    t = re.sub(r'\.[A-Za-z0-9]{2,4}$', '', prepare(text))       # extension
    t = re.sub(r'(?<=[a-z]{2})(?=[A-Z])', ' ', t)                 # camelCase
    t = re.sub(r"[’']s\b", '', t)
    words = re.split(r'[^A-Za-z0-9]+', t.lower())
    out = []
    for w in words:
        if len(w) < 2 or w in NOISE:   # single letters are initials or list markers
            continue
        if re.fullmatch(r'\d+|v\d+|\d+v\d*|site\d+|s\d{2,}|\d+[a-z]?\d*', w) and w != '1572':
            continue
        w = SPELL.get(w, w)
        if expand and w in ABBR:
            out.extend(ABBR[w].split())
        else:
            out.extend(w.split())
    return [stem(w) for w in out]


def stem(w):
    for suf in ('ies', 'es', 's'):
        if len(w) > 4 and w.endswith(suf) and not w.endswith('ss'):
            return w[: -len(suf)] + ('y' if suf == 'ies' else '')
    return w


def load_model():
    with open(MODEL_CSV, encoding='utf-8') as f:
        return list(csv.DictReader(f))


def load_finder():
    if not FINDER_CSV.exists():
        return []
    with open(FINDER_CSV, encoding='utf-8') as f:
        return list(csv.DictReader(f))


class Matcher:
    """Scores every artifact against a query. Higher is better."""

    def __init__(self):
        self.model = load_model()
        self.by_num = {r['artifact']: r for r in self.model}
        self.finder = load_finder()
        self.entries = []   # (artifact, field, label, token set, weight)
        for r in self.model:
            self._add(r['artifact'], 'artifact name', r['artifact_name'], 3.0)
            for s in filter(None, (x.strip() for x in r['sub_artifacts'].split(';'))):
                self._add(r['artifact'], 'sub-artifact', s, 2.6)
            self._add(r['artifact'], 'definition', r['definition'], 0.6)
        for f in self.finder:
            self._add(f['artifact'], 'everyday name (TMFIndex Record Finder, AI-generated)', f['everyday_name'], 2.8, f)
            for aka in filter(None, (x.strip() for x in f['also_called'].split(','))):
                self._add(f['artifact'], 'also called (TMFIndex Record Finder, AI-generated)', aka, 2.4, f)

        # Rare words say more about the document type than common ones ("license" against "investigator").
        df = Counter(w for e in self.entries if e[1] != 'definition' for w in e[3])
        n = sum(e[1] != 'definition' for e in self.entries)
        self.idf = {w: math.log(1 + n / c) for w, c in df.items()}

    def _add(self, num, field, label, weight, extra=None):
        tk = set(tokens(label))
        if tk:
            lv = {LEVEL_WORDS[w] for w in raw_words(label) if w in LEVEL_WORDS} if field != 'definition' else set()
            self.entries.append((num, field, label, tk, weight, extra, lv))

    def search(self, query, top=5):
        q = set(tokens(query))
        if not q:
            return []
        # Words the model and the Record Finder never use are mostly names and codes: they do not count
        # against a match, but a name that is mostly such words is never given high confidence.
        wq = {w: self.idf.get(w, 0) * (0.35 if w in WHO else 1) for w in q}
        unknown = sum(1 for w in q if w not in self.idf and len(w) > 3)
        mostly_unknown = unknown * 2 >= len(q)
        qtypes = q & DOC_TYPES
        total = sum(wq.values()) or 1
        qn = re.findall(r'\b\d{2}\.\d{2}\.\d{2}\b', query or '')
        best = {}
        qlv = {LEVEL_WORDS[w] for w in raw_words(prepare(query)) if w in LEVEL_WORDS}
        for num, field, label, tk, weight, extra, lv in self.entries:
            hit = q & tk
            if not hit:
                continue
            cover_q = sum(wq[w] for w in hit) / total   # how much of the query is explained, rare words counting more
            cover_e = len(hit) / len(tk)         # how much of the entry is matched
            score = weight * (0.65 * cover_q + 0.35 * cover_e)
            if field == 'definition':
                score = min(score, 1.2)
            elif qtypes and not qtypes & tk:
                etypes = tk & DOC_TYPES
                if etypes and not any(g & qtypes and g & tk for g in SAME_TYPE):
                    score *= 0.7             # the name says one kind of document, the entry another
            if qlv and lv and not qlv & lv:
                score *= 0.75                # "Study contact list" is not the "Site contact list"
            elif cover_e == 1 and cover_q > 0.999:
                score += 1.5
            cur = best.get(num)
            if not cur or score > cur['score']:
                best[num] = {'score': round(score, 2), 'matched_on': field, 'matched_text': label,
                             'finder': extra, 'mostly_unknown': mostly_unknown, 'covers_name': cover_q > 0.999}
        # Generic artifacts (Filenote, Relevant Communications...) repeat in every zone:
        # offer all of them, and let the words in the name pick the zone.
        for num in list(best):
            name = self.by_num[num]['artifact_name']
            if name in GENERIC_NAMES:
                for r in self.model:
                    if r['artifact_name'] == name and r['artifact'] not in best:
                        best[r['artifact']] = dict(best[num], score=round(best[num]['score'] - 0.01, 2))
        words = raw_words(prepare(query))
        for num, v in best.items():
            r = self.by_num[num]
            if v['matched_on'] == 'definition':
                continue
            for when, test, bonus in CONTEXT:
                if when(words) and test(r):
                    v['score'] = round(v['score'] + bonus, 2)
            for w, col in LEVEL_WORDS.items():
                if w in words:
                    v['score'] = round(v['score'] + (0.3 if r.get(col) == 'Y' else -0.4), 2)
        for n in qn:
            if n in self.by_num:
                best[n] = {'score': 9.0, 'matched_on': 'artifact number', 'matched_text': n, 'finder': None}
        ranked = sorted(best.items(), key=lambda kv: -kv[1]['score'])[:top]
        return [dict(self.by_num[n], **v) for n, v in ranked]


def confidence(results, query=None):
    """'high', 'medium', 'low' or 'none' for the top result of a search.

    Never 'high' when the name holds an ambiguous abbreviation, or when the top
    result is a generic artifact that repeats in every zone (Filenote and similar)."""
    if not results:
        return 'none'
    s = results[0]['score']
    gap = s - (results[1]['score'] if len(results) > 1 else 0)
    capped = ((query is not None and ambiguity_notes(query)) or results[0]['artifact_name'] in GENERIC_NAMES
              or results[0].get('mostly_unknown')
              # a second artifact also explains every word of the name (Randomization List: 06.03.01 or 11.02.03)
              or (len(results) > 1 and results[1].get('covers_name') and results[1]['matched_on'] != 'definition'))
    if query is not None:   # the name says site/country but the model does not keep the artifact there
        w = raw_words(prepare(query))
        capped = capped or any(k in w and results[0].get(c) != 'Y' for k, c in LEVEL_WORDS.items())
    if s >= 3.5 and gap >= 0.8 and not capped:
        return 'high'
    if s >= 2.0:
        return 'medium'
    return 'low'


def placement(r):
    return (f"Zone {r['zone']} {r['zone_name']} > Section {r['section']} {r['section_name']} > "
            f"{r['artifact']} {r['artifact_name']} ({r['core_or_recommended']})")


def levels(r):
    return ', '.join(l for l, k in (('Trial', 'trial_level'), ('Country', 'country_level'), ('Site', 'site_level')) if r[k]) or 'not stated'


def read_table(path, sheet=None):
    """Rows of a CSV, TSV or Excel file as a list of dicts (header row first)."""
    p = pathlib.Path(path)
    ext = p.suffix.lower()
    if ext in ('.xlsx', '.xlsm'):
        try:
            import openpyxl
        except ImportError:
            raise SystemExit('Reading Excel needs openpyxl (pip install openpyxl), or save the sheet as CSV.')
        wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
        ws = wb[sheet] if sheet else wb.worksheets[0]
        raw = [(n, [('' if c is None else str(c)).strip() for c in row]) for n, row in enumerate(ws.iter_rows(values_only=True), 1)]
        return _rows(raw)
    text = p.read_text(encoding='utf-8-sig', errors='replace')
    dialect = csv.Sniffer().sniff(text[:5000], delimiters=',;\t|') if text.strip() else csv.excel
    raw = [(n, [c.strip() for c in r]) for n, r in enumerate(csv.reader(text.splitlines(), dialect), 1)]
    return _rows(raw)


def _rows(numbered):
    """Rows as dicts. Each dict also has '_sheet_row': the row number a person sees in Excel."""
    numbered = [(n, r) for n, r in numbered if any(r)]
    raw = [r for _, r in numbered]
    h = header_row(raw)
    head = [c or f'Column {i + 1}' for i, c in enumerate(raw[h])]
    out = []
    for n, r in numbered[h + 1:]:
        d = dict(zip(head, r + [''] * (len(head) - len(r))))
        d['_sheet_row'] = n
        out.append(d)
    return out


def header_row(raw):
    """Index of the first row that looks like a header (mostly text, several cells)."""
    for i, r in enumerate(raw[:15]):
        filled = [c for c in r if c]
        if len(filled) >= 2 and sum(not re.fullmatch(r'[\d.\-/ :]+', c) for c in filled) >= len(filled) * 0.8:
            return i
    return 0


def find_column(head, *hints):
    """First column whose name contains one of the hints (case-insensitive)."""
    low = {h: h.lower() for h in head if not h.startswith('_')}
    for hint in hints:
        for h, l in low.items():
            if hint in l:
                return h
    return None


ARTIFACT_NUM = re.compile(r'\b(\d{1,2})[.\-_ ](\d{1,2})[.\-_ ](\d{1,2})\b')


def norm_num(text):
    """'5.4.3', '05-04-03' or '05.04.03' -> '05.04.03'; None if no artifact number."""
    m = ARTIFACT_NUM.search(text or '')
    if not m:
        return None
    return '.'.join(x.zfill(2) for x in m.groups())


# Sites and countries are written many ways in one export ("Site 101", "101", "0101"; "US", "USA",
# "United States"). These give one key for each, so the same site or country is counted once.
COUNTRY_CODES = {   # name: ISO codes (two and three letters)
    'United States': 'us usa', 'United Kingdom': 'uk gb gbr', 'Germany': 'de deu', 'France': 'fr fra', 'Spain': 'es esp',
    'Italy': 'it ita', 'Netherlands': 'nl nld', 'Belgium': 'be bel', 'Austria': 'at aut', 'Poland': 'pl pol',
    'Portugal': 'pt prt', 'Ireland': 'ie irl', 'Sweden': 'se swe', 'Denmark': 'dk dnk', 'Finland': 'fi fin',
    'Norway': 'no nor', 'Iceland': 'is isl', 'Liechtenstein': 'li lie', 'Switzerland': 'ch che', 'Czechia': 'cz cze',
    'Slovakia': 'sk svk', 'Slovenia': 'si svn', 'Hungary': 'hu hun', 'Romania': 'ro rou', 'Bulgaria': 'bg bgr',
    'Croatia': 'hr hrv', 'Greece': 'gr el grc', 'Cyprus': 'cy cyp', 'Malta': 'mt mlt', 'Luxembourg': 'lu lux',
    'Estonia': 'ee est', 'Latvia': 'lv lva', 'Lithuania': 'lt ltu', 'Canada': 'ca can', 'Australia': 'au aus',
    'New Zealand': 'nz nzl', 'Japan': 'jp jpn', 'China': 'cn chn', 'India': 'in ind', 'Brazil': 'br bra',
    'Mexico': 'mx mex', 'Argentina': 'ar arg', 'South Korea': 'kr kor', 'Israel': 'il isr', 'South Africa': 'za zaf',
    'Turkey': 'tr tur', 'Ukraine': 'ua ukr', 'Serbia': 'rs srb', 'Singapore': 'sg sgp', 'Taiwan': 'tw twn',
}
COUNTRY_ALIASES = {
    'u.s': 'United States', 'u.s.a': 'United States', 'united states of america': 'United States', 'america': 'United States',
    'u.k': 'United Kingdom', 'great britain': 'United Kingdom', 'britain': 'United Kingdom', 'england': 'United Kingdom',
    'scotland': 'United Kingdom', 'wales': 'United Kingdom', 'northern ireland': 'United Kingdom', 'deutschland': 'Germany',
    'españa': 'Spain', 'espana': 'Spain', 'italia': 'Italy', 'the netherlands': 'Netherlands', 'holland': 'Netherlands',
    'czech republic': 'Czechia', 'brasil': 'Brazil', 'korea': 'South Korea', 'republic of korea': 'South Korea',
    'türkiye': 'Turkey', 'turkiye': 'Turkey',
}
_COUNTRY_KEY = dict(COUNTRY_ALIASES)
for _name, _codes in COUNTRY_CODES.items():
    _COUNTRY_KEY[_name.lower()] = _name
    for _c in _codes.split():
        _COUNTRY_KEY[_c] = _name
EU_EEA_UK = {'Austria', 'Belgium', 'Bulgaria', 'Croatia', 'Cyprus', 'Czechia', 'Denmark', 'Estonia', 'Finland', 'France', 'Germany',
             'Greece', 'Hungary', 'Ireland', 'Italy', 'Latvia', 'Lithuania', 'Luxembourg', 'Malta', 'Netherlands', 'Poland',
             'Portugal', 'Romania', 'Slovakia', 'Slovenia', 'Spain', 'Sweden', 'Iceland', 'Liechtenstein', 'Norway', 'United Kingdom'}


def country_key(text):
    """One name for a country however it is written ('US', 'usa', 'United States' -> 'United States').
    A country that is not in the list is returned as written."""
    t = ' '.join((text or '').split())
    return _COUNTRY_KEY.get(t.lower().strip('.'), t)


def site_key(text):
    """One key for a site however it is written ('Site 101', 'site-0101', '101 - City Hospital' -> '101').
    A site with no number is returned as written."""
    t = ' '.join((text or '').split())
    m = re.match(r'(?i)(?:site|centre|center|inv(?:estigator)?)?\s*(?:no\.?|number|#|:|-|_)?\s*([A-Za-z]{0,3}[-_]?\d+[A-Za-z]?)\b', t)
    if not m:
        return t
    k = m.group(1).upper()
    return re.sub(r'^(\D*?)[-_]?0+(?=\d)', r'\1', k)
