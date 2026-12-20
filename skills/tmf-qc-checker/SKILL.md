---
name: tmf-qc-checker
description: Run a quality check on a TMF document list or eTMF export (Excel or CSV) and report common problems such as missing or impossible dates, artifact numbers not in the TMF Reference Model, documents that look misfiled, drafts in the TMF, missing site or country, and duplicates. Use when someone shares an eTMF export, a filing tracker or a document list and asks for a QC, a health check, a misfile check or a list of what to fix.
---

# TMF QC Checker

Checks every row of an eTMF export or document list against the CDISC TMF Reference Model v3.3.1 and a set of common QC rules. It writes an issue list and a short report.

Bundled data, in `references/`:

- `tmf_reference_model_v3.3.1.csv`: the model's 250 artifacts, with levels and dating conventions. Public Domain work.
- `record_finder.csv`: everyday document names pointed at artifacts, from the TMFIndex Record Finder. Written with AI, not reviewed by a person; used to spot likely misfiles.

## Steps

1. Save the export in the working folder. Excel needs `openpyxl`; otherwise ask for a CSV.
2. Run, from this skill's `scripts/` folder:

   ```bash
   python3 qc_check.py /path/to/export.xlsx --out study123
   # options: --sheet NAME, --monthfirst or --dayfirst (how to read 03/04/2026),
   #          --today YYYY-MM-DD, --num-col --doc-col --date-col --site-col
   #          --country-col --status-col --version-col --filed-col --name-col --id-col
   ```

   The script prints the columns it used. Check them; if one is wrong, run again with the matching `--...-col` option. An upload, created or expiry date is never used as the document date: if there is no document-date column, the date checks are skipped and the report says so.

   Dates: the script reads 2026-03-10, 20260310, 10-Mar-2026, 10 March 2026, March 10, 2026, 10/03/2026 and Excel date numbers, and ignores a time of day or time zone after the date. For dates like 03/04/2026 it looks at all the dates first. If some only make sense month-first (01/13/2026) and none only day-first, it reads them all month-first and says so; otherwise it reads day first. `--monthfirst` or `--dayfirst` overrides this. If it reports the dates as ambiguous or mixed, ask the person which way round they are before you report any date issue.

   "Site 101", "101" and "0101" count as the same site when looking for duplicates.

3. It writes `study123_issues.csv` (spreadsheet row, document ID if there is one, document, artifact, check, severity, detail) and `study123_report.md`. Row numbers are the rows as the person sees them in Excel.

## The checks

| Check | Severity | What it means |
|---|---|---|
| Artifact missing | High | No artifact number on the row |
| Artifact format | Medium | The value is not zone.section.artifact |
| Artifact not in model | Medium | The number is not in v3.3.1 (may be a company-specific artifact) |
| Artifact name and number disagree | Medium | The artifact name column does not match the model's name for that number |
| Possible misfile | High or Medium | The document name points clearly to a different artifact |
| Date missing | High | No document date (the model's dating convention is shown) |
| Date not valid | Medium | Unknown, partial (Jun 2026) or impossible date, or a format that is not recognised. Two-digit years up to next year are read as 20xx, later ones as 19xx (a CV dated 95 is 1995) |
| Date in the future | High (Low for artifacts the model dates by Effective Date, such as insurance and normal ranges) | Document date after today |
| Dated after filing | Medium | Document date more than a day after the upload or filing date (not checked for Effective Date artifacts) |
| Date implausible | Medium | Before 1990 |
| Site missing / Country missing | Medium | Site-only or country-only artifact with no site or country |
| Level | Low | A site is given for an artifact the model does not keep at site level |
| Status not final | Medium | Status says draft, in progress, pending, awaiting, in review, under review, in QC, QC fail, rejected, returned, query or queried, unclassified or indexing |
| Name suggests a draft or working copy | Low | "draft", "tracked changes", "copy of" or "do not use" in the name. Names with "certified" (certified copies) are not flagged |
| Possible duplicate | Medium | Same name, artifact, site, date and version as another row |

## How to report

1. Read the high-severity issues yourself, especially "Possible misfile": open the model definitions (grep `references/tmf_reference_model_v3.3.1.csv`) and drop any that are clearly fine. Say how many you dropped.
2. Give a short summary: rows checked, rows with issues, the top three kinds of issue, and the first things to fix. Offer the issue list as an Excel file.
3. Keep the tone neutral: these are points to check, not findings against anyone. Use "the model lists" or "the model's dating convention is", not "must".
4. Exports can hold participant numbers, names of site staff and study codes. Do not repeat them in the summary beyond what is needed to find the row; refer to row numbers and document IDs.
5. Say that this is a first pass for a person to review. It is not the QC record and it is not a validated QC tool.

## Limits

The script reads the list, not the documents. It cannot check signatures, content, completeness against the study's expected document list, or whether a document is certified. For what should be there but is not, use the tmf-inspection-readiness skill. Results are a guide: "File according to your own TMF plan."

## Version and status

- Built on the CDISC TMF Reference Model v3.3.1 (11 Aug 2023), still CDISC's current release when this skill was last reviewed. CDISC plans to replace it with a new TMF Standard Model (expected in 2027) that changes the numbering and drops Core/Recommended. If the person works to a newer model or an older version, say that this skill uses v3.3.1 numbers.
- Output is a first pass to help a person. It is not a validated tool, and it is not the filing, QC or inspection record.
- Last reviewed: 18 December 2026 (AI-assisted expert review; see the repository README for the maintenance plan).
- Script updated 20 December 2026: more date formats, US dates detected from the data, and the improved filing matcher for the misfile check.

Source: CDISC TMF Reference Model v3.3.1, https://www.cdisc.org/tmf. Skills from https://tmfindex.com (not affiliated with or endorsed by CDISC).
