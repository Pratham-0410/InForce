# InForce (working name)

An assistant that answers questions from public exam and college notices using the rule that is **still valid**, and shows which older notice it replaced.

## The problem

Notices get revised and corrected. A normal AI search finds the old and new versions together and may quote the old one.

## The idea

1. Read each notice: text, date and reference number.
2. Split it into single facts, because a new notice often changes only part of an old one.
3. Link each changed fact to the one it replaces, and keep the old one as history.
4. Answer only from facts still in force, with the source and what changed.

The AI model reads text and suggests links. Plain code decides what is in force, so that decision can be tested.

## Starting point

Public NTA exam notices. No private or login-only notices.

## Status

Step 1 is done: a hand-checked set of notices. There is no assistant yet.

- `data/notices.json`: 34 NTA notices, each with its official link.
- `data/revisions.json`: 23 cases where a newer notice changes an older one, listing every fact that changed.

```bash
python3 tools/catalogue.py check
python3 tools/catalogue.py download
python3 -m unittest discover -s tests
```

`check` looks for mistakes in the data. `download` saves the PDFs (about 23 MB) to `data/pdfs/`, which is not stored in git. Python is all you need.

## What the notices taught us

- **Most are scans.** 25 of the 34 have no usable text, so reading them needs OCR.
- **Many don't say what they replace.** 13 of the 23 revisions never name the older notice.
- **Some disagree silently.** The October calendar puts CMAT on 7 February 2027. The November CMAT notice says 11 February and doesn't mention the change.
- **"In supersession" can still be partial.** One CUET (UG) notice says this, yet part of the older notice still applies.
- **References can be wrong or unclear.** One notice cites a date that doesn't match the notice we found.

## Ideas and open questions

- Final name
- Features to add
- How to manage the project and its contributors
