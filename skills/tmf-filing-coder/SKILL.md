---
name: tmf-filing-coder
description: Find where a clinical trial document is filed in the TMF Reference Model v3.3.1 (zone, section, artifact number, Core or Recommended). Use when someone gives a file name, document title or description and asks where it goes, what artifact number it is, or wants a list of file names coded to the model, for example "where does an IMV report go", "what artifact is a DOA log" or "code these 40 file names".
---

# TMF Filing Coder

Codes a document to the CDISC TMF Reference Model v3.3.1: Zone > Section > Artifact number > Artifact name, with Core or Recommended, the levels it is kept at (Trial, Country, Site) and its dating convention.

Bundled data, in `references/`:

- `tmf_reference_model_v3.3.1.csv`: all 250 artifacts of the model (11 Aug 2023) with definitions and sub-artifacts. The model is a Public Domain work, as stated in its Model Overview sheet. Label text from this file "From the model".
- `record_finder.csv`: 590 everyday document names and what teams also call them, each pointed at an artifact, from the TMFIndex Record Finder. This list was written with AI and has not been reviewed by a person. Label anything you take from it "AI-generated (TMFIndex Record Finder)".

## How to code a document

1. Run the matcher from this skill's folder. It strips dates, versions, site numbers and file extensions, expands common abbreviations (IMV, DOA, ICF, SIV and others) and searches artifact names, sub-artifacts, definitions and the Record Finder:

   ```bash
   cd scripts
   python3 find_artifact.py "CRA_IMV_Report_Site101_v2.pdf"
   python3 find_artifact.py "DOA log" "PI CV" "temperature log"
   python3 find_artifact.py --list names.txt --csv coded.csv      # one name per line
   ```

   Each result shows the top candidates, a confidence (high, medium, low, none) and what it matched on. British and US spellings both work (licence, randomisation, enrolment). Names of people and study codes in a file name are ignored.

   Confidence is never high when the name holds an ambiguous abbreviation (CTA, PD, CA, RA; the script says what it can mean), when a second artifact fits the name equally well (a randomisation list can be 06.03.01 or 11.02.03), when most of the words are unknown to the model, or when the name says "study" but the match is a site record (or the other way round). Treat medium as "probably, check the definition" and low as "a guess".

2. Read the top candidates' definitions before answering. For anything with medium or low confidence, check the definition in `references/tmf_reference_model_v3.3.1.csv` (search it with grep) and decide which artifact fits.

3. Answer in this format:

   `CRA_IMV_Report_Site101_v2.pdf` → **05.04.03 Monitoring Visit Report** (Core). Zone 05 Site Management > Section 05.04 Site Management. Kept at Site level, dated by Visit Start Date.

   - One clear match: give it, with one line on why.
   - Two or more plausible matches (common for letters, logs and monitoring documents): show the short list with the line of each definition that tells them apart, then ask which fits, or say which you would choose and why.
   - No match: say so. Try one or two other wordings first. Never make up an artifact number.

4. For a list of names, run with `--list` and `--csv`, then check every row that is not high confidence before you hand the file back. Say how many rows you changed by hand.

## Cases that often go wrong

- **CTA** can mean the clinical trial agreement with the site (05.02.12) or the clinical trial application to a regulator (03.01.01). If the name does not say which, ask.
- **An approved document is still that document.** "ICF v3 EC approved" is the consent form (02.02.03); the committee's approval letter is 04.01.02. The same goes for a protocol "approved by" a regulator.
- **Who it was sent to decides the zone.** A submission or notification to a regulator is in Zone 03, to an ethics committee in Zone 04, to investigators or sites in 05.04.09. Safety: the report itself is 07.02.01 (SUSAR) or 07.02.02 (SAE report); sent to a regulator 03.03.01 (an IND safety report is a submission to FDA); to ethics 04.03.01; to investigators 05.04.09. Cover letters go with the submission they cover.
- **Template or completed?** A blank form or template is filed with the plan or template artifact (for example 07.01.01 for SAE form templates); a completed form is filed as the record (07.02.02 for a completed SAE form).
- **Sponsor or site staff?** Training and certificates for site staff are in Zone 05 (05.02.07, 05.03.03). Study-specific training of the sponsor or CRO team is 01.04.04; the model says each person's general training (such as a GCP certificate) belongs in the company learning system.
- **Audits.** The TMF holds the audit certificate (01.01.14), which the model says does not contain the audit report. Most organisations keep audit reports outside the TMF.
- **Generic artifacts** (Filenote, Relevant Communications, Tracking Information, Meeting Material) repeat in every zone. File them in the zone the document is about: a site note to file is 05.05.04, not 01.05.04.
- **Signed consent forms, completed diaries and other participant records** are normally kept at the site (investigator site file or source). They contain personal data; check the TMF plan before filing a copy in the sponsor TMF.

## Things to keep in mind

- Core means the model includes the artifact as a core part of the TMF; Recommended means it is suggested. Describe the model; do not judge it.
- Results are a guide. Organisations adapt the model, so always add: "File according to your own TMF plan." Mention once per conversation that this is v3.3.1 and that numbering may differ in an older version or a company's own index.
- Signed documents held at the site (for example signed consent forms) may live only in the investigator site file. If the question is about the site file, say so.
- Do not add the names of people, sites or studies from the file names to your answer unless the person asked for them.

## What this skill does not do

It does not check what is inside a document, approve filing, or replace an organisation's TMF plan or eTMF configuration. For QC of a whole export use the tmf-qc-checker skill; to map a company index to the model use tmf-index-mapper.

## Version and status

- Built on the CDISC TMF Reference Model v3.3.1 (11 Aug 2023), still CDISC's current release when this skill was last reviewed. CDISC plans to replace it with a new TMF Standard Model (expected in 2027) that changes the numbering and drops Core/Recommended. If the person works to a newer model or an older version, say that this skill uses v3.3.1 numbers.
- Output is a first pass to help a person. It is not a validated tool, and it is not the filing, QC or inspection record.
- Last reviewed: 18 December 2026 (AI-assisted expert review; see the repository README for the maintenance plan).
- Matcher updated 20 December 2026: tested on 195 everyday document names (`tools/filing_regression.csv` in the repository); 193 come back right first time, the other two with the right artifact in the top three, and no wrong answer is given high confidence.

Source: CDISC TMF Reference Model v3.3.1, https://www.cdisc.org/tmf. Skills from https://tmfindex.com (not affiliated with or endorsed by CDISC).
