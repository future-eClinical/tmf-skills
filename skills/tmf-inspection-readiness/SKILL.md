---
name: tmf-inspection-readiness
description: Prepare a TMF for a GCP inspection or audit. Checks an eTMF export against the Core artifacts of the TMF Reference Model v3.3.1 for the trial, each country and each site, based on the milestones the study has passed, then walks through a pre-inspection checklist by zone and writes a short gap report. Use when someone says an inspection or audit is coming, asks "is our TMF inspection ready", wants a TMF completeness or gap check, or wants a pre-inspection checklist.
---

# TMF Inspection Readiness

Two parts: a gap check of what is filed, and a checklist conversation for what a list cannot show. The result is a short gap report.

Bundled files:

- `references/tmf_reference_model_v3.3.1.csv`: the model's 250 artifacts, with levels (trial, country, site) and the milestone by which each is expected. Public Domain work.
- `references/checklist.md`: pre-inspection questions by zone. Written with AI, not reviewed by a person. Label it "AI-generated checklist".
- `scripts/readiness.py`: the gap check.

## Steps

1. **Ask if you do not know**: how far the study has got (start-up, active with sites open, after database lock, or closed with the clinical study report approved), which sites are closed, which regulators may inspect (MHRA, FDA, EU member states), whether it is a drug or device study, and whether an export of the eTMF (with artifact number, status, and site and country if possible) is available.

2. **Run the QC check first** (tmf-qc-checker) when there is an export. The gap check only sees whether a row exists; drafts, misfiles and wrong dates need the QC check.

3. **Gap check**. From `scripts/`:

   ```bash
   python3 readiness.py /path/to/export.xlsx --stage active --out study123
   # stages: startup, active, dblock, closed
   # options: --closed-sites 101,104   sites already closed in an active study
   #          --sites sites.csv         the study's site list (site,country per line), so sites with nothing filed still show
   #                                    (sites and countries may be written any way: "Site 101" or 0101, US or United States)
   #          --not-applicable na.txt   artifact numbers that do not apply to this study
   #          --product drug|device|both (default drug: device-only artifacts are skipped)
   #          --include-recommended, --sheet, --num-col, --site-col, --country-col, --level-col, --status-col
   ```

   It lists Core artifacts with nothing filed at the trial level, for each country and for each site, for every milestone the study has passed, plus four Recommended artifacts inspectors usually ask for first (TMF plan, quality plan, risk management plan, regulatory submission). It also lists:
   - sites and countries with no coded documents at all (ask for the study's site list with `--sites` so none are missed);
   - artifacts tied to "05 Significant Study Event" (only if that event happened) and those with no milestone in the model.

   How it counts: one site or country written several ways in the export ("Site 101", "101", "0101"; "US", "USA", "United States") is counted once. Rows with a non-final status (draft, superseded, in QC) do not count. A site's copy counts only for that site, not for the country or trial. Form FDA 1572 is only expected at US sites (when the country is known), QP certification only in EU/EEA countries and the UK. Close-out artifacts (milestone 09) are checked at stage `closed`, or for the sites given with `--closed-sites`.

   Writes `study123_gaps.csv` and `study123_gaps.md`. The report opens with a "Gaps by place" table (trial, each country, each site): a site or country far above the others is the place to look first, and often means its documents are filed under another site name or level rather than missing. Check that the countries and sites the script printed match the study before you read the gaps.

4. **Sense-check the gaps.** Many gaps are expected: an artifact your organisation files under another number, documents held only in the site file, or something that does not apply (no committee, no device). Ask the person about large groups before calling them gaps, and drop the ones that do not apply.

5. **Checklist.** Go through `references/checklist.md` with the person, zone by zone, or in the order that matters most for the inspection (often Zone 05 Site Management for a site inspection, Zones 01, 03, 07 and 09 for a sponsor inspection). Keep it a conversation: a few questions at a time.

6. **Write the gap report** (as a document or Markdown, whichever the person wants):
   - Date, study stage, what was checked.
   - Gaps by zone, with artifact number and where (trial, country, site).
   - Checklist points answered No, with the evidence that is missing.
   - Actions, with owner and target date if the person gives them.
   - A line saying the report is a guide and the TMF plan and SOPs decide what is required.

## Keep in mind

- Use neutral wording: "nothing is filed under 05.02.04 for site 103", not "site 103 failed". Say "the model lists" rather than "must".
- Do not predict the outcome of an inspection or claim the TMF is "inspection ready". Report what was checked and what was found.
- Exports can contain participant numbers and staff names. Refer to sites and rows, not people.
- For checks on dates, duplicates and misfiles row by row, use the tmf-qc-checker skill. For terminology under ICH E6(R3), use ich-e6r3-wording.

## Version and status

- Built on the CDISC TMF Reference Model v3.3.1 (11 Aug 2023), still CDISC's current release when this skill was last reviewed. CDISC plans to replace it with a new TMF Standard Model (expected in 2027) that changes the numbering and drops Core/Recommended. If the person works to a newer model or an older version, say that this skill uses v3.3.1 numbers.
- Output is a first pass to help a person. It is not a validated tool, and it is not the filing, QC or inspection record.
- Last reviewed: 18 December 2026 (AI-assisted expert review; see the repository README for the maintenance plan).
- Script updated 20 December 2026: sites and countries written in different ways are counted once; gaps by place table added.

Source: CDISC TMF Reference Model v3.3.1, https://www.cdisc.org/tmf. Skills from https://tmfindex.com (not affiliated with or endorsed by CDISC).
