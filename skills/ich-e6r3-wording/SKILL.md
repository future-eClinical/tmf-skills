---
name: ich-e6r3-wording
description: Update SOPs, TMF plans, work instructions and training text from ICH E6(R2) wording to ICH E6(R3) terms, such as trial participant instead of subject, essential records instead of essential documents, source records, service provider and computerised systems. Use when someone asks to bring a document in line with E6(R3), check it for old GCP terms, or explain what wording changed between E6(R2) and E6(R3).
---

# ICH E6(R3) Wording Updater

Finds E6(R2) wording in a document and suggests the E6(R3) term, sentence by sentence. Some changes are safe to make everywhere (essential documents → essential records); others need a person to read the sentence (subject can mean a person or a topic).

Bundled files:

- `references/term_map.csv`: the term changes, each with a pattern, the E6(R3) wording, the action (`replace` or `review`) and a note. AI-assisted summary of the sources below; check it against the guideline before relying on it.
- `scripts/scan_terms.py`: scans .docx, .txt or .md files.

## Steps

1. Save the document in the working folder (Word, text or Markdown). For PDFs, extract the text first.
2. Scan it, from this skill's folder:

   ```bash
   python3 scripts/scan_terms.py /path/to/SOP-012.docx --out sop012
   python3 scripts/scan_terms.py notes.md --out notes --apply     # .txt/.md: also writes a copy with the 'replace' rules applied
   ```

   `sop012_terms.csv` lists every match: paragraph, text found, suggestion, action, the sentence around it and a note.

3. Go through the matches:
   - `replace`: the change is safe in almost every sentence. Still read the sentence.
   - `review`: read the sentence and decide. Leave "subject to", "subject matter" and topics; keep "CRO" where it names the kind of company; keep "contract" where the legal documents use that word; only change "CRF" to "data acquisition tool" where all data collection tools are meant.
4. Give the result the way the person wants it:
   - a table of changes (paragraph, current text, proposed text, reason), or
   - a revised document. For Word files, make the edits with tracked changes so the document owner can accept them; do not overwrite the original.
5. Mention anything the terms alone do not cover. E6(R3) also changed the approach (risk proportionality, quality by design, data governance, oversight of service providers), and an SOP may need new content, not just new words. Point these out; do not write new procedure content unless asked.

## Key changes (from the sources below)

| E6(R2) | E6(R3) |
|---|---|
| Subject, trial subject | Trial participant |
| Subject identification code | Trial participant identification code |
| Essential documents (section 8) | Essential records (Appendix C, "Essential records for the conduct of a Clinical Trial") |
| Source documents and data | Source records and data |
| Contract research organisation (CRO) | Service provider (covers CROs and other parties) |
| Contract (glossary) | Agreement |
| Electronic trial data handling systems | Computerised systems |
| (new) | Data acquisition tool, metadata, data integrity, signature, assent, reference safety information |

Dates: in the EU, the principles and Annex 1 apply from 23 July 2025 and Annex 2 from 15 January 2027 (EMA). Check the date for the person's own region; it varies.

## Keep in mind

- Only the person's organisation can decide when its documents move to E6(R3). Do not say a document is "non-compliant"; say which wording is from E6(R2).
- Quote the guideline only briefly and give the section number.
- For filing questions under the new terms, use the tmf-filing-coder skill.

## Version and status

- Output is a first pass to help a person, not a validated tool. The term map is an AI-assisted summary; check it against the guideline.
- Last reviewed: 18 December 2026 (AI-assisted expert review; see the repository README for the maintenance plan).

## Sources (checked 17 December 2026)

- ICH E6(R3) Guideline for good clinical practice, Step 5, EMA: https://www.ema.europa.eu/en/documents/scientific-guideline/ich-e6r3-guideline-good-clinical-practice-step-5_en.pdf
- ACRP, ICH E6(R2) to ICH E6(R3) comparison (28 Jan 2025): https://acrpnet.org/wp-content/uploads/2025/01/ICH-E6R2-to-ICH-E6R3-Comparison-01.28.25.pdf

Skills from https://tmfindex.com. Not affiliated with or endorsed by ICH, EMA or CDISC. Not regulatory or legal advice.
