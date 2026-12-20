"""Corrections from the expert review of December 2026, applied on top of TMFIndex's data.

Filed in links follow TMFIndex's rule: a link only where the v3.3.1 artifact's own name,
sub-artifact or definition names the record.

The Record Finder and Acronyms A-Z rows come from TMFIndex (tools/build_data.py).
Until the same corrections are made in TMFIndex itself, they are kept here so that
a rebuild does not lose them. build_data.py applies them after it writes the CSVs.

Run on its own to apply them to the CSVs in tools/data/ now:
  python3 -I tools/data_fixes.py
Every change is idempotent: running it twice gives the same files.
"""
import csv
import pathlib

DATA = pathlib.Path(__file__).resolve().parent / 'data'

# Record Finder ------------------------------------------------------------
# Edit rows found by everyday_name: {field: new value}
FINDER_EDIT = {
    'SAE report form': {
        'also_called': 'SAE form, initial SAE form, follow-up SAE form, completed SAE form, initial or follow-up SAE report'},
    'SAE form template': {
        'everyday_name': 'Blank SAE form template',
        'also_called': 'Safety reporting forms template, blank SAE form'},
    'SUSAR report': {
        'also_called': 'CIOMS I, MedWatch 3500A (US)',
        'why': 'The safety report itself. Its submission to a regulator is 03.03.01, to ethics 04.03.01, to investigators 05.04.09.'},
    'SUSAR submission to the regulator': {
        'also_called': 'Expedited report cover letter, IND safety report (US)',
        'why': 'An IND safety report is by definition the report submitted to FDA (21 CFR 312.32(c)), so it is filed with the submissions to the regulator.'},
    'GCP training certificate (site)': {
        'everyday_name': 'GCP training certificate (site staff)',
        'also_called': 'ICH-GCP certificate for the PI or site staff'},
    'Pre-study visit report': {
        'also_called': 'PSV, PSV report, site selection visit report, SSV report, site qualification visit report, SQV, SEV'},
    'Site IP release': {
        'also_called': 'Green light, regulatory green light, drug release form, green light form, site activation letter, site activation checklist'},
    'CTA amendment (CA)': {'also_called': 'CTA-A (Canada), C.05.008'},
    'CTA notification (CA)': {'also_called': 'CTA-N (Canada), C.05.007'},
}
# New rows (skipped if a row with the same everyday_name already exists)
FINDER_ADD = [
    {'everyday_name': 'Ethics submission cover letter', 'also_called': 'EC cover letter, IRB cover letter, REC cover letter, IEC cover letter',
     'artifact': '04.01.01', 'sub_artifact': 'IRB or IEC Submission', 'how_sure': 'Usual',
     'why': 'A cover letter sent with an ethics submission is part of that submission; regulatory cover letters go to 03.01.01.',
     'topic': 'Regulatory and ethics'},
    {'everyday_name': 'Sponsor or CRO staff GCP certificate', 'also_called': 'CRA GCP certificate, CTM GCP certificate, monitor GCP certificate',
     'artifact': '01.04.04', 'sub_artifact': 'Trial Team Training Certificate', 'how_sure': 'Varies',
     'why': "Usually not filed in the trial TMF: the model's 01.04.04 says each person's general training belongs in the company learning system. File here only if the TMF plan asks for it.",
     'topic': 'Staff, CVs and training'},
    {'everyday_name': 'CRA or study team EDC training certificate', 'also_called': 'CRA protocol training, monitor EDC training, study team system training',
     'artifact': '01.04.04', 'sub_artifact': 'Trial Team Training Certificate', 'how_sure': 'Usual',
     'why': "The model's 01.04.04 covers study-specific training of the sponsor or CRO trial team, including EDC training. Site staff training is 05.03.03.",
     'topic': 'Staff, CVs and training'},
    {'everyday_name': 'Audit report', 'also_called': 'Internal audit report, vendor audit report, site audit report',
     'artifact': '01.01.14', 'sub_artifact': 'Audit Certificate', 'how_sure': 'Varies',
     'why': "Most organisations keep audit reports outside the TMF; the TMF holds the audit certificate (01.01.14), which the model says does not contain the report. Follow your SOP.",
     'topic': 'Communications, meetings and TMF oversight'},
]

# Acronyms -----------------------------------------------------------------
# Edit rows found by (acronym, stands_for): {field: new value}
ACRONYM_EDIT = {
    ('AxMP', 'Auxiliary Medicinal Product'): {
        'meaning': 'A medicine used in a trial as the protocol describes, such as a rescue or background drug, that is not the medicine being tested. EU term (Regulation 536/2014) that replaced NIMP; the UK still uses NIMP.',
        'filed_in': '06.05.01', 'related': 'IMP, NIMP'},
    ('SAE', 'Serious Adverse Event'): {
        'meaning': 'An adverse event that causes death, is life-threatening, needs or prolongs hospital care, causes lasting disability or is a birth defect, or is another important medical event that needs action to prevent one of these. Sites report it to the sponsor fast, usually within 24 hours.'},
    ('NTF', 'Note to File'): {
        'meaning': 'A short signed note that explains a gap, mistake or decision in the files. Filed as the Filenote of the zone it concerns (for example 01.05.04 or 05.05.04); 01.01.15 is the trial-wide list of notes.',
        'filed_in': '01.05.04 05.05.04 01.01.15'},
    ('LAR', 'Legally Authorised Representative'): {
        'meaning': 'A person allowed by law to consent for a participant who cannot consent themselves. US term (21 CFR 50); ICH E6 says legally acceptable representative and the EU CTR says legally designated representative.'},
    ('RSI', 'Reference Safety Information'): {
        'meaning': 'The list of expected serious adverse reactions, in the IB or SmPC, used to decide whether a serious reaction is unexpected (a SUSAR).'},
    ('TMF', 'Trial Master File'): {
        'meaning': 'The essential records that let anyone reconstruct how a trial was run and check it was run properly.'},
    ('TMF RM', 'TMF Reference Model'): {
        'meaning': "The CDISC TMF Reference Model: a shared list of TMF zones, sections and artifacts, maintained by CDISC."},
    ('CR', 'Compliance Report'): {
        'meaning': 'A report on how well the TMF meets its requirements, usually completeness, timeliness and quality measures from the eTMF. A house term rather than a standard acronym: in clinical research CR more often means change request or, at FDA, complete response.'},
    ('IIS', 'Investigator-Initiated Study'): {
        'meaning': 'A trial designed and run by an investigator, who acts as sponsor. Also IIT.'},
}
ACRONYM_REMOVE = set()
ACRONYM_ADD = [
    {'acronym': 'NIMP', 'stands_for': 'Non-Investigational Medicinal Product', 'category': 'Supplies and samples',
     'meaning': 'A medicine used in a trial that is not the medicine being tested, such as a rescue or background drug. UK legal term (from 28 April 2026); the EU now says AxMP.',
     'filed_in': '06.05.01', 'related': 'AxMP, IMP'},
    {'acronym': 'SM', 'stands_for': 'Substantial Modification', 'category': 'Quality and regulation',
     'meaning': 'A change to an approved trial that needs approval before it is made. EU CTR term, and the UK term since 28 April 2026 (before that, substantial amendment).',
     'filed_in': '03.01.01', 'related': 'CTA, CTIS'},
    {'acronym': 'SA', 'stands_for': 'Substantial Amendment', 'category': 'Quality and regulation',
     'meaning': 'The older UK and EU Directive term for a change that needs approval. Now substantial modification in the EU and, since 28 April 2026, in the UK.',
     'filed_in': '03.01.01', 'related': 'SM'},
    {'acronym': 'RFI', 'stands_for': 'Request for Information', 'category': 'Quality and regulation',
     'meaning': 'Questions from a regulator or ethics committee during review of an application, which the sponsor must answer by a deadline.',
     'filed_in': '04.01.01', 'related': 'CTA, CTIS'},
    {'acronym': 'IEC', 'stands_for': 'Independent Ethics Committee', 'category': 'Roles and organisations',
     'meaning': 'The ICH term for the committee that reviews a trial to protect participants. Called IRB in the US and REC in the UK.',
     'filed_in': '04.01.01', 'related': 'IRB, EC'},
    {'acronym': 'SI', 'stands_for': 'Sub-Investigator', 'category': 'Roles and organisations',
     'meaning': 'A member of the site team, supervised by the PI, who does trial tasks delegated to them. SI can also mean site initiation; check the context.',
     'filed_in': '05.02.05', 'related': 'PI, Sub-I, SIV'},
    {'acronym': 'SI', 'stands_for': 'Site Initiation', 'category': 'Trial conduct',
     'meaning': 'The visit or meeting that trains the site and confirms it is ready to start. Also SIV. SI can also mean sub-investigator.',
     'filed_in': '05.03.01', 'related': 'SIV'},
    {'acronym': 'ACT EU', 'stands_for': 'Accelerating Clinical Trials in the EU', 'category': 'Quality and regulation',
     'meaning': 'A joint initiative of the European Commission, the heads of medicines agencies and EMA to make the EU a better place to run trials.',
     'filed_in': '', 'related': 'EMA, EU CTR'},
    {'acronym': 'CTQ', 'stands_for': 'Critical to Quality factors', 'category': 'Quality and regulation',
     'meaning': 'The parts of a trial that matter most for participant safety and reliable results, which ICH E8(R1) and E6(R3) ask teams to identify and protect.',
     'filed_in': '', 'related': 'RBQM, QTL'},
    {'acronym': 'QA', 'stands_for': 'Quality Assurance', 'category': 'Quality and regulation',
     'meaning': 'The planned checks, such as audits, that show trial work follows GCP, the protocol and SOPs.',
     'filed_in': '', 'related': 'QC, CAPA'},
    {'acronym': 'GMP', 'stands_for': 'Good Manufacturing Practice', 'category': 'Quality and regulation',
     'meaning': 'The rules for making and controlling medicines, including investigational ones.',
     'filed_in': '06.02.03', 'related': 'IMP, QP'},
    {'acronym': 'SAR', 'stands_for': 'Serious Adverse Reaction', 'category': 'Safety',
     'meaning': 'A serious adverse event that is thought to be caused by the medicine. If it is also unexpected, it is a SUSAR.',
     'filed_in': '', 'related': 'SAE, SUSAR, RSI'},
]


def _rw(name):
    p = DATA / name
    with open(p, encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    return p, rows


def _write(p, rows):
    with open(p, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def apply_finder(rows):
    by = {r['everyday_name']: r for r in rows}
    for name, ch in FINDER_EDIT.items():
        r = by.get(name)
        if r is None:   # already renamed on an earlier run
            continue
        r.update(ch)
    names = {r['everyday_name'] for r in rows}
    rows += [dict(a) for a in FINDER_ADD if a['everyday_name'] not in names]
    return rows


def apply_acronyms(rows):
    rows = [r for r in rows if (r['acronym'], r['stands_for']) not in ACRONYM_REMOVE]
    for r in rows:
        r.update(ACRONYM_EDIT.get((r['acronym'], r['stands_for']), {}))
    have = {(r['acronym'], r['stands_for']) for r in rows}
    rows += [dict(a) for a in ACRONYM_ADD if (a['acronym'], a['stands_for']) not in have]
    return rows


def apply_all():
    p, rows = _rw('record_finder.csv'); _write(p, apply_finder(rows))
    p, rows = _rw('acronyms.csv'); _write(p, apply_acronyms(rows))


if __name__ == '__main__':
    apply_all()
    print('Applied the review corrections to tools/data/record_finder.csv and acronyms.csv')
