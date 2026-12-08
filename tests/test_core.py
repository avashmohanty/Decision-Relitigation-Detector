import os
import sys
from datetime import date

import pytest

from decision_relitigation import detect, load_meetings, parse_meeting, tokenize
from decision_relitigation.core import load_synonyms

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
NOTES = os.path.join(ROOT, "data/sample_notes")
SYN = os.path.join(ROOT, "data/synonyms.json")


def write(tmp_path, name, body):
    p = tmp_path / name
    p.write_text(body)
    return str(p)


def test_parse_meeting_fields(tmp_path):
    p = write(tmp_path, "a.md", "# T\nDate: 2026-01-02\nAttendees: 4\nDuration: 30\n"
              "- chat\nDECISION: [X1] Do the thing.\n- REVISIT-OK: new data\nREVISIT-OK: new data\n")
    m = parse_meeting(p)
    assert m.when == date(2026, 1, 2) and m.attendees == 4 and m.duration_min == 30
    assert m.decisions[0].decision_id == "X1" and m.decisions[0].text == "Do the thing."
    assert any(s.revisit_ok for s in m.segments)


def test_missing_date_raises(tmp_path):
    p = write(tmp_path, "a.md", "# T\nAttendees: 4\nDuration: 30\n- x\n")
    with pytest.raises(ValueError, match="Date"):
        parse_meeting(p)


def test_missing_attendees_raises(tmp_path):
    p = write(tmp_path, "a.md", "# T\nDate: 2026-01-02\n- x\n")
    with pytest.raises(ValueError, match="Attendees"):
        parse_meeting(p)


def test_tokenize_synonyms_and_stopwords():
    syn = {"cutover": ["go-live"]}
    assert tokenize("The go-live plan", syn) == tokenize("the cutover plan")
    assert "the" not in tokenize("the plan")


def test_revisit_ok_is_excluded(tmp_path):
    a = write(tmp_path, "a.md", "# A\nDate: 2026-01-01\nAttendees: 5\nDuration: 60\n"
              "DECISION: [D1] Adopt tool alpha for ticket intake.\n")
    b = write(tmp_path, "b.md", "# B\nDate: 2026-01-08\nAttendees: 5\nDuration: 60\n"
              "- Adopt tool alpha for ticket intake?\n")
    c = write(tmp_path, "c.md", "# C\nDate: 2026-01-15\nAttendees: 5\nDuration: 60\n"
              "REVISIT-OK: Adopt tool alpha for ticket intake? Pricing changed.\n")
    res = detect([parse_meeting(a), parse_meeting(b), parse_meeting(c)], 0.35, 1)
    assert [str(e.meeting_date) for e in res[0].reopenings] == ["2026-01-08"]


def test_cost_model(tmp_path):
    a = write(tmp_path, "a.md", "# A\nDate: 2026-01-01\nAttendees: 5\nDuration: 60\n"
              "DECISION: [D1] Adopt tool alpha for ticket intake.\n")
    b = write(tmp_path, "b.md", "# B\nDate: 2026-01-08\nAttendees: 6\nDuration: 60\n"
              "- Adopt tool alpha for ticket intake?\n- Unrelated lunch plans.\n")
    res = detect([parse_meeting(a), parse_meeting(b)], 0.35, 1)
    # 6 people * 60 min / 2 lines / 60 = 3.0 person-hours
    assert res[0].person_hours == pytest.approx(3.0)


def test_same_day_meetings_do_not_match(tmp_path):
    a = write(tmp_path, "a.md", "# A\nDate: 2026-01-01\nAttendees: 5\nDuration: 60\n"
              "DECISION: [D1] Adopt tool alpha.\n- Adopt tool alpha.\n")
    res = detect([parse_meeting(a)], 0.35, 1)
    assert res[0].recurrences == 0


def test_sample_notes_planted_result():
    res = detect(load_meetings(NOTES), 0.35, 2, load_synonyms(SYN))
    flagged = {r.decision_id for r in res if r.flagged}
    assert flagged == {"D1", "D2", "D3"}
    d6 = next(r for r in res if r.decision_id == "D6")
    assert d6.recurrences == 1 and not d6.flagged


def test_legit_revisit_not_counted():
    res = detect(load_meetings(NOTES), 0.35, 2, load_synonyms(SYN))
    d3 = next(r for r in res if r.decision_id == "D3")
    assert "2026-03-18" not in {str(e.meeting_date) for e in d3.reopenings}


def test_benchmark_event_metrics():
    from benchmarks.evaluate import evaluate
    r = evaluate(0.35)
    assert r["event_precision"] == 1.0
    assert r["event_recall"] >= 0.85
    assert r["flag_precision"] == 1.0 and r["flag_recall"] == 1.0
