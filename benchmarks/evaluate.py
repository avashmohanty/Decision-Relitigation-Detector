"""Score the detector against the planted ground truth in data/ground_truth.json."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from decision_relitigation import detect, load_meetings  # noqa: E402
from decision_relitigation.core import load_synonyms  # noqa: E402


def evaluate(threshold=0.35, min_rec=2):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    gt = json.load(open(os.path.join(root, "data/ground_truth.json"), encoding="utf-8"))
    res = detect(load_meetings(os.path.join(root, "data/sample_notes")), threshold, min_rec,
                 load_synonyms(os.path.join(root, "data/synonyms.json")))
    found = {(r.decision_id, str(e.meeting_date)) for r in res for e in r.reopenings}
    truth = {(e["decision"], e["meeting_date"]) for e in gt["reopening_events"]}
    tp = len(found & truth)
    ev_p, ev_r = tp / max(1, len(found)), tp / len(truth)
    flagged = {r.decision_id for r in res if r.flagged}
    gtf = set(gt["flagged_decisions"])
    fp_ = len(flagged & gtf)
    return {
        "threshold": threshold, "events_found": len(found), "events_true": len(truth), "tp": tp,
        "event_precision": ev_p, "event_recall": ev_r,
        "flag_precision": fp_ / max(1, len(flagged)), "flag_recall": fp_ / len(gtf),
        "missed": sorted(truth - found), "false_positives": sorted(found - truth),
    }


if __name__ == "__main__":
    for t in (0.25, 0.30, 0.35, 0.40, 0.50):
        r = evaluate(t)
        print(f"thr={t:.2f} events {r['tp']}/{r['events_true']} true, found {r['events_found']} | "
              f"event P={r['event_precision']:.2f} R={r['event_recall']:.2f} | "
              f"flag P={r['flag_precision']:.2f} R={r['flag_recall']:.2f}")
    r = evaluate()
    print("default missed:", r["missed"])
    print("default false positives:", r["false_positives"])

# Created by Avash Mohanty, 2026
