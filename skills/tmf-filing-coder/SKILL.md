---
name: tmf-filing-coder
description: Find where a clinical trial document is filed in the TMF Reference Model v3.3.1 (zone, section, artifact number, Core or Recommended). Use when someone gives a file name, document title or description and asks where it goes, what artifact number it is, or wants a list of file names coded to the model, for example "where does an IMV report go", "what artifact is a DOA log" or "code these 40 file names".
---

# TMF Filing Coder

Codes a document to the CDISC TMF Reference Model v3.3.1: Zone > Section > Artifact number > Artifact name, with Core or Recommended, the levels it is kept at (Trial, Country, Site) and its dating convention.

Bundled data, in `references/`:

- `tmf_reference_model_v3.3.1.csv`: all 250 artifacts of the model (11 Aug 2023) with definitions and sub-artifacts. The model is a Public Domain work, as stated in its Model Overview sheet. Label text from this file "From the model".
- `record_finder.csv`: 586 everyday document names and what teams also call them, each pointed at an artifact, from the TMFIndex Record Finder. This list was written with AI and has not been reviewed by a person. Label anything you take from it "AI-generated (TMFIndex Record Finder)".

## How to code a document

1. Run the matcher from this skill's folder. It strips dates, versions, site numbers and file extensions, expands common abbreviations (IMV, DOA, ICF, SIV and others) and searches artifact names, sub-artifacts, definitions and the Record Finder:

   ```bash
   cd scripts
   python3 find_artifact.py "CRA_IMV_Report_Site101_v2.pdf"
   python3 find_artifact.py "DOA log" "PI CV" "temperature log"
   python3 find_artifact.py --list names.txt --csv coded.csv      # one name per line
   ```

   Each result shows the top candidates, a confidence (high, medium, low, none) and what it matched on.

2. Read the top candidates' definitions before answering. For anything with medium or low confidence, check the definition in `references/tmf_reference_model_v3.3.1.csv` (search it with grep) and decide which artifact fits.

3. Answer in this format:

   `CRA_IMV_Report_Site101_v2.pdf` → **05.04.03 Monitoring Visit Report** (Core). Zone 05 Site Management > Section 05.04 Site Management. Kept at Site level, dated by Visit Start Date.

   - One clear match: give it, with one line on why.
   - Two or more plausible matches (common for letters, logs and monitoring documents): show the short list with the line of each definition that tells them apart, then ask which fits, or say which you would choose and why.
   - No match: say so. Try one or two other wordings first. Never make up an artifact number.

4. For a list of names, run with `--list` and `--csv`, then check every row that is not high confidence before you hand the file back. Say how many rows you changed by hand.

## Things to keep in mind

- Core means the model includes the artifact as a core part of the TMF; Recommended means it is suggested. Describe the model; do not judge it.
- Results are a guide. Organisations adapt the model, so always add: "File according to your own TMF plan." Mention once per conversation that this is v3.3.1 and that numbering may differ in an older version or a company's own index.
- Signed documents held at the site (for example signed consent forms) may live only in the investigator site file. If the question is about the site file, say so.
- Do not add the names of people, sites or studies from the file names to your answer unless the person asked for them.

## What this skill does not do

It does not check what is inside a document, approve filing, or replace an organisation's TMF plan or eTMF configuration. For QC of a whole export use the tmf-qc-checker skill; to map a company index to the model use tmf-index-mapper.

Source: CDISC TMF Reference Model v3.3.1, https://www.cdisc.org/tmf. Skills from https://tmfindex.com (not affiliated with or endorsed by CDISC).
