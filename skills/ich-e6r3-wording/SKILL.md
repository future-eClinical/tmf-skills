---
name: ich-e6r3-wording
description: Update SOPs, TMF plans, work instructions and training text from ICH E6(R2) wording to ICH E6(R3) terms, such as trial participant instead of subject, essential records instead of essential documents, source records, service provider and computerised systems. Use when someone asks to bring a document in line with E6(R3), check it for old GCP terms, get a Word copy with the wording changes as tracked changes, or explain what wording changed between E6(R2) and E6(R3).
---

# ICH E6(R3) Wording Updater

Finds E6(R2) wording in a document and suggests the E6(R3) term, sentence by sentence. Some changes are safe to make everywhere (essential documents → essential records); others need a person to read the sentence (subject can mean a person or a topic).

Bundled files:

- `references/term_map.csv`: the term changes, each with a pattern, the E6(R3) wording, the action (`replace` or `review`) and a note. AI-assisted summary of the sources below; check it against the guideline before relying on it.
- `scripts/scan_terms.py`: scans .docx, .txt or .md files. In Word files it reads the body, tables, headers, footers, footnotes and endnotes.

## Steps

1. Save the document in the working folder (Word, text or Markdown). For PDFs, extract the text first.
2. Scan it, from this skill's folder:

   ```bash
   python3 scripts/scan_terms.py /path/to/SOP-012.docx --out sop012
   python3 scripts/scan_terms.py /path/to/SOP-012.docx --out sop012 --apply --author "Name of the reviewer"
   ```

   `--apply` also writes a copy with the `replace` rules applied: `sop012_updated.docx` for a Word file, with every change as a tracked change (formatting kept) that the document owner accepts or rejects in Word, or `notes_updated.md` for text and Markdown. The original file is never changed. `--author` sets the name on the tracked changes.

   Left unchanged and listed in `sop012_skipped.csv` for a person: sentences that quote or cite a law or guideline, sentences that also have a `review` match, and in Word files any words that cross a change of formatting, a link, a text box or an earlier tracked change.

   `sop012_terms.csv` lists every match: paragraph, text found, suggestion, action, the sentence around it and a note.

3. Go through the matches:
   - `replace`: the change is safe in almost every sentence. Still read the sentence.
   - `review`: read the sentence and decide. Leave "subject to", "subject matter", topics and "data subject" (GDPR); keep "CRO" where it names the company or where US regulations or a contract use it; keep "contract" where the legal documents use that word; keep "case report form", which is still an E6(R3) term.
   - Never change quoted legal text or citations. EU CTR Articles 57 and 58 and Directive 2005/28/EC still say "essential documents", and a citation of E6(R2) should keep the E6(R2) title.
4. Give the result the way the person wants it:
   - a table of changes (paragraph, current text, proposed text, reason), or
   - a revised document. For Word files, give the `_updated.docx` from `--apply` together with the skipped list, and say how many changes are tracked and how many places still need a person. Make any `review` changes the person agrees to as tracked changes too; do not overwrite the original.
5. Mention anything the terms alone do not cover. E6(R3) also changed the approach: critical to quality factors and risk proportionality, quality by design, data governance, sponsor oversight of service providers, computerised systems validation proportionate to risk, remote and electronic consent, and (Annex 2) decentralised and pragmatic elements and real-world data. An SOP may need new content, not just new words. Point these out; do not write new procedure content unless asked.

## Key changes (from the sources below)

| E6(R2) | E6(R3) |
|---|---|
| Subject, trial subject | Trial participant |
| Subject identification code | Trial participant identification code |
| Essential documents (section 8) | Essential records (Appendix C, "Essential records for the conduct of a Clinical Trial") |
| Source data; source documents (two glossary terms) | Source records (one term covering documents and data) |
| Source document verification | Source data verification (and source data review), section 3.11.4 |
| Contract research organisation (CRO) | Service provider, the broader term. The glossary keeps CRO as a cross-reference |
| Contract (glossary) | Agreement |
| Electronic trial data handling systems | Computerised systems |
| Case report form (CRF) | Unchanged: still an E6(R3) term. "Data acquisition tools" is the wider term for all ways of collecting data |
| (new) | Data acquisition tool, metadata, data integrity, signature, assent, reference safety information |

## Where E6(R3) applies (status checked 18 December 2026)

| Region | Principles and Annex 1 | Annex 2 |
|---|---|---|
| ICH | Final (Step 4) 6 Jan 2025 | Final (Step 4) 3 Jun 2026; consolidated E6(R3) published 16 Jun 2026 |
| EU (EMA) | Effective 23 Jul 2025 | Effective 15 Jan 2027. Legal basis: sponsors and investigators take appropriate account of ICH guidelines (EU CTR Article 47) |
| US (FDA) | Final guidance Sep 2025 | Final guidance Dec 2026. Guidance is not binding; FDA regulations still say "subject" |
| UK (MHRA) | The ICH GCP principles are a legal requirement from 28 Apr 2026; the annexes are guidance to have due regard to | As for Annex 1 |
| Canada | Implemented 1 Apr 2026 | Check Health Canada's notice |
| Japan | Not confirmed from an official notice; check PMDA and MHLW | Check PMDA |

Dates change: check the person's own region before quoting one. Sources: ICH (consolidated guideline above), EMA E6 page, FDA guidance pages for E6(R3) and E6(R3) Annex 2, Health Canada notice of 17 Oct 2025, MHRA guidance on compliance with ICH E6 GCP in the UK.

## Keep in mind

- Only the person's organisation can decide when its documents move to E6(R3). Do not say a document is "non-compliant"; say which wording is from E6(R2).
- Quote the guideline only briefly and give the section number.
- For filing questions under the new terms, use the tmf-filing-coder skill.

## Version and status

- Output is a first pass to help a person, not a validated tool. The term map is an AI-assisted summary; check it against the guideline.
- Last reviewed: 18 December 2026 (AI-assisted expert review; see the repository README for the maintenance plan).
- Script updated 20 December 2026: Word copy with tracked changes; headers, footers and notes scanned.

## Sources (checked 18 December 2026)

- ICH E6(R3) consolidated guideline, Step 4 (16 Jun 2026), the primary source: https://database.ich.org/sites/default/files/ICH%20E6%28R3%29_Step4_FinalConsolidatedGuideline_2026_0616_.pdf
- EMA, ICH E6 Good clinical practice (Step 5 versions and EU dates): https://www.ema.europa.eu/en/scientific-guidelines/ich-e6-good-clinical-practice
- ACRP, ICH E6(R2) to ICH E6(R3) comparison (28 Jan 2025), secondary, for orientation only: https://acrpnet.org/wp-content/uploads/2025/01/ICH-E6R2-to-ICH-E6R3-Comparison-01.28.25.pdf

Skills from https://tmfindex.com. Not affiliated with or endorsed by ICH, EMA or CDISC. Not regulatory or legal advice.
