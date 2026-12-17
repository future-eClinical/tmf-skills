---
name: tmf-acronym-explainer
description: Explain clinical trial and TMF acronyms in plain words, with the TMF Reference Model artifact each one is usually filed in. Use when someone asks what an acronym means (DOA, SUSAR, CRA, IMV, ALCOA+), pastes text full of acronyms and wants them spelled out, or wants a glossary for a document, SOP or training deck.
---

# TMF Acronym Explainer

Spells out clinical trial acronyms, says what each one means in a sentence, and points to where the related records are filed in the TMF Reference Model v3.3.1.

Bundled data, in `references/`:

- `acronyms.csv`: the TMFIndex Acronyms A–Z list: 109 acronyms with meanings and 14 more spelled out only. "Filed in" links are given only where the TMF Reference Model names the record; many acronyms have none. The plain-words meanings and the links were written with AI and have not been reviewed by a person. Label them "AI-generated (TMFIndex Acronyms A–Z)".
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
- Regional terms differ (for example AxMP replaced NIMP in the EU). Say which region a term belongs to when it matters.

Source: TMFIndex Acronyms A–Z, https://tmfindex.com. TMF Reference Model v3.3.1, https://www.cdisc.org/tmf. TMFIndex is not affiliated with or endorsed by CDISC.
