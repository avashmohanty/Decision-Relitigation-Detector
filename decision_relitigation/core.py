"""Parse meeting notes, match later discussion against earlier decisions (TF-IDF), price the waste.

Standard library only. No LLM, no network.

Notes convention (plain Markdown):
    # Title
    Date: 2026-01-14
    Attendees: 6
    Duration: 60            <- minutes
    - any discussion line
    DECISION: [D1] Use blue-green deployment for the cutover.   <- [D1] id is optional
    REVISIT-OK: new information line                           <- excluded from detection
"""
from __future__ import annotations

import json
import math
import os
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List, Optional

STOPWORDS = set("""a an the and or but of to in on for with at by from as is are was were be been it this that
these those we you they i our us their its not no do does did should would could will can may might about
again then than so if into over under per via vs""".split())

DECISION_RE = re.compile(r"^\s*(?:[-*]\s*)?DECISION:\s*(?:\[(?P<id>[\w-]+)\]\s*)?(?P<text>.+)$", re.I)
REVISIT_RE = re.compile(r"^\s*(?:[-*]\s*)?REVISIT-OK:\s*(?P<text>.+)$", re.I)
META_RE = re.compile(r"^\s*(date|attendees|duration)\s*:\s*(.+)$", re.I)


@dataclass
class Segment:
    text: str
    kind: str = "discussion"       # discussion | decision
    revisit_ok: bool = False
    decision_id: Optional[str] = None


@dataclass
class Meeting:
    path: str
    title: str
    when: date
    attendees: int
    duration_min: int
    segments: List[Segment] = field(default_factory=list)

    @property
    def decisions(self) -> List[Segment]:
        return [s for s in self.segments if s.kind == "decision"]


def parse_meeting(path: str) -> Meeting:
    title, when, attendees, duration = os.path.basename(path), None, 0, 0
    segs: List[Segment] = []
    auto = 0
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.strip()
            if not line:
                continue
            if line.startswith("#"):
                if line.startswith("# ") and title == os.path.basename(path):
                    title = line[2:].strip()
                continue
            m = META_RE.match(line)
            if m:
                k, v = m.group(1).lower(), m.group(2).strip()
                if k == "date":
                    when = date.fromisoformat(v)
                elif k == "attendees":
                    attendees = int(v)
                else:
                    duration = int(v)
                continue
            m = DECISION_RE.match(line)
            if m:
                auto += 1
                segs.append(Segment(m.group("text").strip(), "decision",
                                    decision_id=m.group("id")))
                continue
            m = REVISIT_RE.match(line)
            if m:
                segs.append(Segment(m.group("text").strip(), revisit_ok=True))
                continue
            segs.append(Segment(re.sub(r"^[-*]\s*", "", line)))
    if when is None:
        raise ValueError(f"{path}: missing 'Date: YYYY-MM-DD'")
    if attendees <= 0 or duration <= 0:
        raise ValueError(f"{path}: 'Attendees' and 'Duration' (minutes) must be positive integers")
    return Meeting(path, title, when, attendees, duration, segs)


def load_meetings(folder: str) -> List[Meeting]:
    files = sorted(f for f in os.listdir(folder) if f.lower().endswith((".md", ".txt")))
    ms = [parse_meeting(os.path.join(folder, f)) for f in files]
    ms.sort(key=lambda m: m.when)
    # assign stable ids to decisions without one
    for m in ms:
        for i, s in enumerate(m.decisions, start=1):
            if not s.decision_id:
                s.decision_id = f"{m.when.isoformat()}-{i}"
    return ms


# ---------- text processing ----------

def load_synonyms(path: Optional[str]) -> Dict[str, List[str]]:
    if not path:
        return {}
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _apply_synonyms(text: str, synonyms: Dict[str, List[str]]) -> str:
    for canon, variants in synonyms.items():
        for v in sorted(variants, key=len, reverse=True):
            text = re.sub(r"\b" + re.escape(v) + r"\b", canon, text, flags=re.I)
    return text


def _stem(w: str) -> str:
    for suf in ("ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[: -len(suf)]
    return w


def tokenize(text: str, synonyms: Optional[Dict[str, List[str]]] = None) -> List[str]:
    text = _apply_synonyms(text, synonyms or {}).lower()
    return [_stem(t) for t in re.findall(r"[a-z0-9]+", text) if t not in STOPWORDS and len(t) > 1]


def _vectors(docs: List[List[str]]):
    n = len(docs)
    df = Counter(t for d in docs for t in set(d))
    idf = {t: math.log((1 + n) / (1 + c)) + 1 for t, c in df.items()}
    vecs = []
    for d in docs:
        tf = Counter(d)
        v = {t: c * idf[t] for t, c in tf.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        vecs.append({t: x / norm for t, x in v.items()})
    return vecs


def _cos(a: Dict[str, float], b: Dict[str, float]) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(t, 0.0) for t, x in a.items())


# ---------- detection ----------

@dataclass
class Reopening:
    decision_id: str
    meeting_date: date
    meeting_title: str
    segment: str
    similarity: float
    person_hours: float
    segments_matched: int


@dataclass
class DecisionResult:
    decision_id: str
    text: str
    decided_on: date
    reopenings: List[Reopening]
    flagged: bool

    @property
    def recurrences(self) -> int:
        return len(self.reopenings)

    @property
    def person_hours(self) -> float:
        return sum(r.person_hours for r in self.reopenings)


def detect(meetings: List[Meeting], threshold: float = 0.35, min_recurrences: int = 2,
           synonyms: Optional[Dict[str, List[str]]] = None) -> List[DecisionResult]:
    meetings = sorted(meetings, key=lambda m: m.when)
    flat = [(mi, si, s) for mi, m in enumerate(meetings) for si, s in enumerate(m.segments)]
    vecs = _vectors([tokenize(s.text, synonyms) for _, _, s in flat])
    index = {(mi, si): vecs[k] for k, (mi, si, _) in enumerate(flat)}

    decisions = [(mi, s) for mi, m in enumerate(meetings) for s in m.decisions]
    events: Dict[str, Dict[int, list]] = defaultdict(lambda: defaultdict(list))

    for mj, m in enumerate(meetings):
        for sj, seg in enumerate(m.segments):
            if seg.revisit_ok:
                continue
            best_id, best_sim = None, 0.0
            for mi, d in decisions:
                if meetings[mi].when >= m.when or d is seg:
                    continue
                di = meetings[mi].segments.index(d)
                sim = _cos(index[(mj, sj)], index[(mi, di)])
                if sim > best_sim:
                    best_id, best_sim = d.decision_id, sim
            if best_id is not None and best_sim >= threshold:
                events[best_id][mj].append((best_sim, seg.text))

    results = []
    for mi, d in decisions:
        reops = []
        for mj, hits in sorted(events.get(d.decision_id, {}).items()):
            m = meetings[mj]
            share = m.attendees * m.duration_min / max(1, len(m.segments)) / 60.0
            top = max(hits)
            reops.append(Reopening(d.decision_id, m.when, m.title, top[1], top[0],
                                   share * len(hits), len(hits)))
        results.append(DecisionResult(d.decision_id, d.text, meetings[mi].when, reops,
                                      len(reops) >= min_recurrences))
    results.sort(key=lambda r: (-r.person_hours, r.decided_on))
    return results


def render_markdown(results: List[DecisionResult], threshold: float, min_recurrences: int) -> str:
    flagged = [r for r in results if r.flagged]
    total = sum(r.person_hours for r in flagged)
    lines = [
        "# Decision re-litigation report", "",
        f"Threshold: cosine >= {threshold}; flagged when re-opened in >= {min_recurrences} later meetings.",
        f"Flagged decisions: **{len(flagged)}** | Estimated cost of re-discussion: **{total:.1f} person-hours**", "",
        "| Decision | Decided | Re-opened | Person-hours | Flagged |",
        "|---|---|---:|---:|:--:|",
    ]
    for r in results:
        lines.append(f"| {r.decision_id}: {r.text[:70]} | {r.decided_on} | {r.recurrences} | "
                     f"{r.person_hours:.1f} | {'yes' if r.flagged else ''} |")
    lines += ["", "## Evidence (flagged decisions)", ""]
    for r in flagged:
        lines.append(f"**{r.decision_id}** {r.text}")
        for e in r.reopenings:
            lines.append(f"- {e.meeting_date} (sim {e.similarity:.2f}, {e.person_hours:.1f} ph): {e.segment}")
        lines.append("")
    lines += ["Cost model: attendees x duration, split equally across a meeting's recorded lines.",
              "This is a review prompt, not a verdict: some re-discussion is healthy."]
    return "\n".join(lines) + "\n"

# Created by Avash Mohanty, 2026
