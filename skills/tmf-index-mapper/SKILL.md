---
name: tmf-index-mapper
description: Map a sponsor's or CRO's own TMF index (Excel or CSV) onto the TMF Reference Model v3.3.1, row by row, and list the gaps both ways. Use when someone shares their company or study TMF index and asks how it lines up with the Reference Model, which model artifacts it is missing, which of its rows have no model equivalent, or wants a crosswalk between their numbering and the model.
---

# TMF Index Mapper

Reads an organisation's own TMF index and lines each row up with the CDISC TMF Reference Model v3.3.1. It writes a crosswalk file and a short report of gaps.

Bundled data, in `references/`:

- `tmf_reference_model_v3.3.1.csv`: the model's 250 artifacts. The model is a Public Domain work.
- `record_finder.csv`: everyday document names pointed at artifacts, from the TMFIndex Record Finder. Written with AI, not reviewed by a person; used only to suggest matches.

## Steps

1. Save the person's file in the working folder. Excel (.xlsx) needs `openpyxl`; otherwise ask for a CSV.
2. Run, from this skill's `scripts/` folder:

   ```bash
   python3 map_index.py /path/to/index.xlsx --out acme
   # options: --sheet "Index" --num-col "Ref #" --name-col "Document Type"
   ```

   The script prints which columns it used. If it picked the wrong ones (for example a level or owner column), run again with `--num-col` and `--name-col`.

3. It writes:
   - `acme_mapping.csv`: each row with the model artifact it maps to and how it matched:
     - *Same number and name*: the row uses the model's number and wording.
     - *Same number, a sub-artifact name*: the row is one of the model's sub-artifacts.
     - *Same number, different name: check*: the number exists, but the name points somewhere else. Often a renumbered or customised row.
     - *Name matches the model*: no usable number, but the name is a model artifact or sub-artifact.
     - *Suggested from the name (high/medium/low confidence): check*: a best guess that a person should confirm.
     - *No match: company-specific or needs a person*.
   - `acme_report.md`: counts, model artifacts with no row (Core first within each zone), model artifacts with several rows, and the rows to check.

4. Review every "check" row yourself before you hand the results over: read the model definition (grep `references/tmf_reference_model_v3.3.1.csv`) and correct the suggestion if it is wrong. Treat low-confidence suggestions as "no match" unless the definition clearly fits. Say how many you changed.

5. Give the person a short summary: how many rows map cleanly, how many need a decision, and the Core artifacts with no row grouped by zone. Offer the mapping as an Excel file if they want one.

## Things to keep in mind

- A model artifact with no row is not automatically a problem. The organisation may file it under another artifact, keep it outside the TMF, or not need it for this kind of trial. Present gaps as questions to check, not findings.
- Describe the model; do not judge it or the organisation's choices. Use "the model lists", not "you must".
- Index files can contain study names, people's names or sites. Do not repeat them beyond what the answer needs.
- Results are a guide: "File according to your own TMF plan."

## Version and status

- Built on the CDISC TMF Reference Model v3.3.1 (11 Aug 2023), still CDISC's current release when this skill was last reviewed. CDISC plans to replace it with a new TMF Standard Model (expected in 2027) that changes the numbering and drops Core/Recommended. If the person works to a newer model or an older version, say that this skill uses v3.3.1 numbers.
- Output is a first pass to help a person. It is not a validated tool, and it is not the filing, QC or inspection record.
- Last reviewed: 18 December 2026 (AI-assisted expert review; see the repository README for the maintenance plan).

Source: CDISC TMF Reference Model v3.3.1, https://www.cdisc.org/tmf. Skills from https://tmfindex.com (not affiliated with or endorsed by CDISC).
