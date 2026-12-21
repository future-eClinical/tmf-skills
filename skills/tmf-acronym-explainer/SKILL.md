---
name: tmf-acronym-explainer
description: Explain clinical trial and TMF acronyms in plain words, with the TMF Reference Model artifact each one is usually filed in. Use when someone asks what an acronym means (DOA, SUSAR, CRA, IMV, ALCOA+), pastes text full of acronyms and wants them spelled out, or wants a glossary for a document, SOP or training deck.
---

# TMF Acronym Explainer

Spells out clinical trial acronyms, says what each one means in a sentence, and points to where the related records are filed in the TMF Reference Model v3.3.1.

Bundled data, in `references/`:

- `acronyms.csv`: the TMFIndex Acronyms A–Z list: the acronyms with plain-words meanings, plus some spelled out only. "Filed in" links are given only where the TMF Reference Model names the record; many acronyms have none. The plain-words meanings and the links were written with AI and have not been reviewed by a person. Label them "AI-generated (TMFIndex Acronyms A–Z)". The topic "AI in the TMF" holds 20 AI terms (AI, LLM, RAG, EU AI Act and others); they have no Filed in link, some point to a How AI Works chapter ("Learn more") and two carry an official source link ("Source"), which you can give with the answer.
- `tmf_reference_model_v3.3.1.csv`: the model's 250 artifacts, used to name the artifact numbers. The model is a Public Domain work.

## How to use it

From this skill's folder:

```bash
cd scripts
python3 acronym.py DOA SUSAR IMV            # look up acronyms
python3 acronym.py --text pasted.txt        # find and explain every acronym in a text
python3 acronym.py --all                    # the whole list, for a glossary
```

For pasted text, save it to a file first, then use `--text`.

## How to answer

1. For each acronym in the list, give: **ACRONYM**: what it stands for. One plain sentence on what it means. Filed in: artifact number and name (if the list gives one).
2. For acronyms not in the list, explain them from your own knowledge and mark them "Not in the TMFIndex list". If an acronym has more than one common meaning in clinical research (SI can mean Sub-Investigator or Site Initiation; PD can mean Protocol Deviation or Pharmacodynamics), give the likely meaning from the context and name the other one. If there is no context, ask.
3. For a glossary, sort the entries A to Z and keep each meaning to one line.
4. Use plain language. Avoid stacking more acronyms in the explanation.

## Things to keep in mind

- Filing links are a guide: "File according to your own TMF plan."
- ICH E6(R3) prefers "trial participant" to "subject" and "essential records" to "essential documents". If the text is being updated to E6(R3) wording, suggest the ich-e6r3-wording skill.
- Regional terms differ. For example, AxMP replaced NIMP in the EU, but the UK still uses NIMP. Since 28 April 2026 UK law says participant, trial location, substantial modification and notifiable trial. Say which region a term belongs to when it matters.
- When the script says an acronym has several meanings (CTA, SI), pick the one that fits the context and name the others, or ask.

## Version and status

- Built on the CDISC TMF Reference Model v3.3.1 (11 Aug 2023), still CDISC's current release when this skill was last reviewed. CDISC plans to replace it with a new TMF Standard Model (expected in 2027) that changes the numbering and drops Core/Recommended. If the person works to a newer model or an older version, say that this skill uses v3.3.1 numbers.
- Output is a first pass to help a person. It is not a validated tool, and it is not the filing, QC or inspection record.
- Last reviewed: 18 December 2026 (AI-assisted expert review; see the repository README for the maintenance plan).

Source: TMFIndex Acronyms A–Z, https://tmfindex.com. TMF Reference Model v3.3.1, https://www.cdisc.org/tmf. TMFIndex is not affiliated with or endorsed by CDISC.
