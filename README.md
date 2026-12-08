# decision-relitigation-detector

Find the decisions your team keeps re-making, and put a person-hours price on it.

![Timeline of three decisions, each marked by a square, with orange circles for every later meeting that re-opened it, labelled with re-opening counts and person-hours.](assets/sample_output.png)

![Social card for decision-relitigation-detector: timeline of re-opened decisions with the measured result of 8 of 9 planted re-openings found.](assets/linkedin_card.png)

## Problem
- A decision is recorded, then quietly reopened in later meetings because the rationale was lost or someone never accepted it.
- Action-item trackers miss this: the decision looks closed while the same debate keeps filling the calendar.

## Approach
- Notes follow a light convention: `Date:`, `Attendees:`, `Duration:` (minutes) and `DECISION: [D1] ...` lines.
- Every later line is matched against earlier decisions with **TF-IDF cosine similarity** (pure Python, no LLM, nothing leaves your machine). Each line is assigned to its single best-matching decision.
- A decision is **flagged** when it is reopened in 2 or more later meetings (configurable).
- **Cost** = attendees x duration, split equally across a meeting's recorded lines.
- `REVISIT-OK:` lines (new information that legitimately reopens a decision) are excluded.
- An optional `synonyms.json` maps variants ("go-live" to "cutover").
- `templates/decision_card.md` forces rationale, dissent and a revisit trigger to be recorded, so detection is paired with prevention.

## Measured result (synthetic benchmark)
Run on 12 **synthetic** steering notes with 9 planted re-openings, 6 decisions and 1 legitimate revisit (`data/ground_truth.json`).

| Threshold | Re-openings found (of 9) | Event precision | Event recall | Decisions flagged correctly |
|---:|---:|---:|---:|---:|
| 0.30 | 8 | 1.00 | 0.89 | 3 of 3 |
| **0.35 (default)** | **8** | **1.00** | **0.89** | **3 of 3** |
| 0.40 | 6 | 1.00 | 0.67 | 2 of 3 |
| 0.50 | 4 | 1.00 | 0.44 | 1 of 3 |

- At the default threshold the tool flags the 3 planted decisions and **11.5 person-hours** of re-discussion, excludes the `REVISIT-OK` line, and leaves the once-reopened decision unflagged.
- It misses 1 planted event: "Should we look at other suppliers for card processing?" shares no vocabulary with "Select Vendor X for the payments gateway". TF-IDF cannot see paraphrase.
- Caveat: the sample notes were written by the author, so precision of 1.00 is partly by construction. One match (go-live vs cutover) sits exactly at the 0.35 threshold. Expect false positives and misses on real notes, and tune the threshold on a labelled sample of your own.

## Quick start
```bash
pip install -r requirements.txt
python -m decision_relitigation data/sample_notes --synonyms data/synonyms.json --out out
python benchmarks/evaluate.py
python -m pytest -q
```

## Limits
- Needs consistent note-taking. Retrofitting messy historical notes is mostly futile.
- Lexical matching misses paraphrases and can match unrelated lines that reuse the same nouns.
- Some re-discussion is healthy. Treat the report as a review prompt, not a verdict.
- The cost model is an estimate (equal split per line), not time tracking.

## License
MIT. All sample notes are synthetic.

Created by Avash Mohanty, 2026
