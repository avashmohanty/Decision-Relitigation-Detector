"""Regenerate assets/sample_output.png and assets/linkedin_card.png from the synthetic sample notes."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from card import make_card  # noqa: E402
from decision_relitigation import detect, load_meetings  # noqa: E402
from decision_relitigation.core import load_synonyms  # noqa: E402
from decision_relitigation.plot import plot_timeline  # noqa: E402

res = detect(load_meetings(os.path.join(ROOT, "data/sample_notes")), 0.35, 2,
             load_synonyms(os.path.join(ROOT, "data/synonyms.json")))
os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
plot_timeline(res, path=os.path.join(ROOT, "assets/sample_output.png"))
make_card(
    os.path.join(ROOT, "assets/linkedin_card.png"), "decision-relitigation-detector",
    "Find the decisions your team keeps re-making, and price the waste.",
    ["TF-IDF match of new discussion against past decisions",
     "REVISIT-OK tag keeps legitimate reopenings out",
     "Person-hours cost per re-opened decision"],
    "8 of 9 planted re-openings found, 0 false positives, 11.5 person-hours flagged across 3 decisions.",
    lambda ax: plot_timeline(res, ax=ax),
)
print("assets written")

# Created by Avash Mohanty, 2026
