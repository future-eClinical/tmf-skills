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
2. Ask which version of the Reference Model the index was built on (or whether it is the company's own numbering). Artifact numbers moved between versions, so a number from an older index can mean a different artifact in v3.3.1. Only pass `--model-version 3.3.1` when the person confirms it; otherwise every number match is marked for checking and rows are mapped by name.
3. Run, from this skill's `scripts/` folder:

   ```bash
   python3 map_index.py /path/to/index.xlsx --out acme --model-version 3.3.1
   # options: --sheet "Index" --num-col "Ref #" --name-col "Document Type" --level-col "Level"
   ```

   The script prints which columns it used. If it picked the wrong ones (for example an owner column), run again with `--num-col`, `--name-col` and `--level-col`. A level column (Trial, Country, Site) helps place generic artifacts such as Filenote and is checked against the levels the model keeps each artifact at.

4. It writes:
   - `acme_mapping.csv`: each row with the model artifact it maps to and how it matched:
     - *Same number and name* / *Same number, similar name*: the row uses the model's number and wording.
     - *Same number, a sub-artifact name*: the row is one of the model's sub-artifacts.
     - *Same number, different name: check*: the number exists, but the name points somewhere else. Often a renumbered or customised row.
     - *Name matches the model*: no usable number, but the name is a model artifact or sub-artifact.
     - *Suggested from the name (high/medium/low confidence): check*: a best guess that a person should confirm.
     - *No match: company-specific or needs a person*.
     - `also_maps_to`: a combined row (such as "Protocol & Amendments") that seems to cover more than one model artifact (one-to-many). These rows often need splitting in an eTMF set-up.
     - Empty `decision`, `final_artifact`, `reviewer`, `date` and `rationale` columns for the person who signs off the crosswalk.
   - `acme_report.md`: counts, model artifacts with no row (Core first within each zone), artifacts possibly covered pending review, model artifacts with several rows, and the flagged rows.

   Only confirmed matches count an artifact as covered. A suggested, conflicting or combined row puts the artifact under "possibly covered, pending review", so a guess never hides a gap.

5. Check every flagged row yourself before you hand the results over: read the model definition (grep `references/tmf_reference_model_v3.3.1.csv`) and correct the suggestion if it is wrong. Treat low-confidence suggestions as "no match" unless the definition clearly fits. Say how many you changed.

6. Give the person a short summary: how many rows map cleanly, how many need a decision, and the Core artifacts with no row grouped by zone. Make clear that every mapping, including exact matches, is a proposal: a person who knows the organisation's TMF plan accepts or changes each row and records who decided and when. Offer the mapping as an Excel file if they want one.

## How mappings work

- **One-to-many**: one company row covers several model artifacts (for example "CV & GCP certificate"). Note every artifact; the row may need splitting.
- **Many-to-one**: several company rows map to one model artifact, usually because the company lists sub-artifacts or levels separately. This is normal.
- **Company-specific rows**: rows with no model equivalent are kept as they are and listed, not forced onto an artifact.
- **Levels**: the model keeps each artifact at trial, country and/or site level. A company row at a level the model does not use for that artifact is flagged.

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
