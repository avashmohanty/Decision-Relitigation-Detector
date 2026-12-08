from __future__ import annotations

from typing import List, Optional

from .core import DecisionResult


def plot_timeline(results: List[DecisionResult], ax=None, path: Optional[str] = None, only_flagged=True):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rows = [r for r in results if r.flagged or not only_flagged]
    rows.sort(key=lambda r: r.decided_on)
    own = ax is None
    if own:
        fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    for y, r in enumerate(rows[::-1]):
        ax.plot([r.decided_on], [y], marker="s", color="#1f3a5f", ms=9, zorder=3)
        for e in r.reopenings:
            ax.plot([r.decided_on, e.meeting_date], [y, y], ":", color="#bbbbbb", zorder=1)
            ax.plot([e.meeting_date], [y], marker="o", color="#e07b00", ms=7, zorder=3)
        ax.text(r.decided_on, y + 0.28, f"{r.decision_id}: {r.recurrences}x, {r.person_hours:.1f} ph",
                fontsize=8, color="#1f3a5f")
    ax.set_yticks([])
    ax.set_ylim(-0.7, max(1, len(rows)) - 0.1)
    ax.margins(x=0.08)
    ax.tick_params(axis="x", labelsize=8)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.set_title("Decision (square) and later re-openings (circle)", fontsize=9)
    if own:
        fig.autofmt_xdate()
        fig.tight_layout()
        if path:
            fig.savefig(path)
        plt.close(fig)
    return ax

# Created by Avash Mohanty, 2026
