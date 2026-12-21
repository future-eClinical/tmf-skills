# TMF skills

Free AI skills for Trial Master File work, from [TMFIndex](https://tmfindex.com). A skill is a folder of written steps, small scripts and reference data that teaches an AI assistant to do one job the same way every time. These skills use the skill format Claude reads (a folder with a SKILL.md file).

They are built on the CDISC TMF Reference Model v3.3.1 (still CDISC's current release in December 2026; CDISC plans a new TMF Standard Model in 2027) and work offline: nothing you give them is sent anywhere by the scripts.

| Skill | What it does | Download |
|---|---|---|
| [TMF Filing Coder](skills/tmf-filing-coder) | Give it a document name, file name or description; it returns the zone, section and artifact number from the Reference Model. Codes whole lists too. | [zip](https://github.com/future-eClinical/tmf-skills/raw/main/dist/tmf-filing-coder.zip) |
| [Acronym Explainer](skills/tmf-acronym-explainer) | Spells out clinical trial acronyms in plain words, with where the related records are filed. Explains every acronym in a pasted text. | [zip](https://github.com/future-eClinical/tmf-skills/raw/main/dist/tmf-acronym-explainer.zip) |
| [Index Mapper](skills/tmf-index-mapper) | Maps a sponsor's or CRO's own TMF index (Excel or CSV) onto the Reference Model and lists the gaps both ways. | [zip](https://github.com/future-eClinical/tmf-skills/raw/main/dist/tmf-index-mapper.zip) |
| [TMF QC Checker](skills/tmf-qc-checker) | Checks a document list or eTMF export for missing or impossible dates, unknown artifact numbers, likely misfiles, drafts and duplicates. | [zip](https://github.com/future-eClinical/tmf-skills/raw/main/dist/tmf-qc-checker.zip) |
| [Inspection Readiness Check](skills/tmf-inspection-readiness) | Finds Core artifacts with nothing filed for the trial, each country and each site at the study's stage, walks through a checklist by zone and writes a short gap report. | [zip](https://github.com/future-eClinical/tmf-skills/raw/main/dist/tmf-inspection-readiness.zip) |
| [E6(R3) Wording Updater](skills/ich-e6r3-wording) | Finds ICH E6(R2) wording in SOPs and TMF plans and suggests the E6(R3) terms, such as essential records and trial participant. For Word files it writes a copy with the safe changes as tracked changes. | [zip](https://github.com/future-eClinical/tmf-skills/raw/main/dist/ich-e6r3-wording.zip) |

## Install

**Claude (web, desktop and mobile apps).** Download the skill's zip. In Claude, open Plugins in the sidebar (or Customize > Skills), choose Add, then Upload, and pick the zip. "Code execution and file creation" needs to be on under Settings > Capabilities. Skills you add there also load in Claude Code when you sign in with the same account. See [Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

**Claude Code, by hand.** Unzip the skill into `~/.claude/skills/` (for you) or `.claude/skills/` inside a project, so that you have for example `~/.claude/skills/tmf-filing-coder/SKILL.md`.

**Other assistants.** Each skill is a plain folder: `SKILL.md` holds the instructions, `scripts/` the Python scripts (standard library; reading Excel needs `openpyxl`) and `references/` the data. Any assistant that can read files and run Python can follow them.

Then just ask, for example "Where does a DOA log go in the TMF?" or "QC this eTMF export".

## Where the data comes from

| File | Source | Label |
|---|---|---|
| `tmf_reference_model_v3.3.1.csv` | CDISC TMF Reference Model v3.3.1 (11 Aug 2023), all 250 artifacts. A Public Domain work, as stated in the model file. | From the model |
| `record_finder.csv` | TMFIndex Record Finder: 590 everyday document names and what teams also call them, each pointed at an artifact. | AI-generated, not reviewed by a person |
| `acronyms.csv` | TMFIndex Acronyms A–Z: 141 acronyms with plain-words meanings, including 20 AI terms under "AI in the TMF" (14 more spelled out only), and filing links where the Reference Model names the record. | AI-generated, not reviewed by a person |
| `checklist.md` (Inspection Readiness) | Written for this skill, using the model's zones. | AI-generated, not reviewed by a person |
| `term_map.csv` (E6(R3) Wording) | Summary of the ICH E6(R3) guideline and the ACRP E6(R2) to E6(R3) comparison, with links in the skill. | AI-assisted summary; check against the guideline |

## Please note

- Results are a guide and a first pass for a person to review. The skills are not validated tools, and their output is not the filing, QC or inspection record. Organisations adapt the Reference Model: file according to your own TMF plan.
- These skills are not affiliated with or endorsed by CDISC, ICH or any regulator, and are not regulatory or legal advice.
- The scripts run on your own computer or in your assistant's sandbox. Exports and indexes can contain personal data; follow your organisation's rules before sharing them with any AI assistant.

## For maintainers

The skills share one helper (`tools/common/tmf_lookup.py`) and the reference files in `tools/data/`. After changing either:

```bash
python3 -I tools/sync.py         # copy the shared files into each skill and rebuild dist/*.zip
python3 -I tools/test_skills.py  # run every skill on the files in examples/
```

`tools/build_data.py` rebuilds `tools/data/` from TMFIndex's source files, then applies the corrections in `tools/data_fixes.py`. Those corrections came from the December 2026 expert review; once the same fixes are made in TMFIndex they can be removed from that file.

`tools/test_skills.py` runs each script under `python3 -I` on the files in `examples/` (including a messy export with US dates and sites written three ways, and a Word SOP), checks the document names in `tools/filing_regression.csv` (195 everyday names with the artifacts a TMF coder would accept: at least 98% must come back right first time, and a wrong answer must never be given high confidence), and checks every data link against the model. Add a line to `tools/filing_regression.csv` whenever a wrong result is found.

### Keeping the skills current

Each skill states the date it was last reviewed. Re-check them on a schedule and when the sources change:

| Skill | Check every | Check early when |
|---|---|---|
| TMF Filing Coder, Index Mapper | 3 months | CDISC publishes a new TMF model (TMF Standard Model expected 2027); country rules change |
| TMF QC Checker | 6 months | EMA, MHRA or ICH guidance on records or computerised systems changes |
| Inspection Readiness Check | 3 months | New MHRA inspection metrics report; FDA BIMO programme revisions; EMA GCP inspection guidance; UK clinical trials guidance |
| Acronym Explainer | 6 months | New EU, UK or FDA terms; the TMFIndex acronym list changes |
| E6(R3) Wording Updater | 6 months | ICH Q&A or corrections; FDA, MHRA, Health Canada or PMDA implementation news |

A check reads each "required", date or regulation claim against its source, runs the tests and updates the "Last reviewed" line. The data labelled "AI-generated, not reviewed by a person" keeps that label until a TMF professional has signed it off, with their name and the date.

Found a wrong filing link or a bug? Open an issue.

MIT licence. The Reference Model data is a Public Domain work.
