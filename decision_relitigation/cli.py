from __future__ import annotations

import argparse
import csv
import os

from .core import detect, load_meetings, load_synonyms, render_markdown


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="decision-relitigation")
    p.add_argument("notes_dir", help="folder of .md/.txt meeting notes")
    p.add_argument("--threshold", type=float, default=0.35, help="cosine similarity cut-off")
    p.add_argument("--min-recurrences", type=int, default=2)
    p.add_argument("--synonyms", help="JSON {canonical: [variants]}")
    p.add_argument("--out", default="out")
    a = p.parse_args(argv)

    meetings = load_meetings(a.notes_dir)
    results = detect(meetings, a.threshold, a.min_recurrences, load_synonyms(a.synonyms))
    os.makedirs(a.out, exist_ok=True)
    md = render_markdown(results, a.threshold, a.min_recurrences)
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(md)
    with open(os.path.join(a.out, "reopenings.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["decision_id", "decided_on", "meeting_date", "similarity", "person_hours", "line"])
        for r in results:
            for e in r.reopenings:
                w.writerow([r.decision_id, r.decided_on, e.meeting_date, f"{e.similarity:.3f}",
                            f"{e.person_hours:.2f}", e.segment])
    print(md)
    try:
        from .plot import plot_timeline
        plot_timeline(results, path=os.path.join(a.out, "timeline.png"))
    except ImportError:
        print("matplotlib not installed: skipped timeline.png")
    return 0

# Created by Avash Mohanty, 2026
