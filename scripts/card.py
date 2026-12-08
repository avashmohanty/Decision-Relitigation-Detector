"""Shared helper: draws the 1200x627 LinkedIn / social card around a chart."""
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

NAVY, GREY, ORANGE = "#1f3a5f", "#5b6770", "#e07b00"


def make_card(path, repo, pitch, bullets, measured, draw_chart, note="Sample output on synthetic data"):
    fig = plt.figure(figsize=(12, 6.27), dpi=100, facecolor="#f4f6f9")
    bg = fig.add_axes([0, 0, 1, 1])
    bg.axis("off")
    bg.set_xlim(0, 1)
    bg.set_ylim(0, 1)
    bg.text(0.04, 0.91, "OPEN-SOURCE PM TOOLKIT", fontsize=10, color=ORANGE, fontweight="bold")
    bg.text(0.04, 0.82, repo, fontsize=min(27, 380 / (0.62 * len(repo))), color=NAVY, fontweight="bold", family="monospace")
    bg.text(0.04, 0.74, "\n".join(textwrap.wrap(pitch, 38)), fontsize=14, color="#222222", va="top")
    y = 0.50
    for b in bullets:
        bg.text(0.04, y, "\u25a0", fontsize=8, color=NAVY, va="top")
        bg.text(0.07, y + 0.005, "\n".join(textwrap.wrap(b, 40)), fontsize=11.5, color="#333333", va="top")
        y -= 0.095
    bg.add_patch(FancyBboxPatch((0.035, 0.085), 0.43, 0.115, boxstyle="round,pad=0.005,rounding_size=0.01",
                                fc="#ffffff", ec="#d5dbe3", lw=1))
    bg.text(0.05, 0.19, "MEASURED RESULT (SYNTHETIC BENCHMARK)", fontsize=8, color=GREY, fontweight="bold", va="top")
    bg.text(0.05, 0.165, "\n".join(textwrap.wrap(measured, 52)), fontsize=10.5, color=NAVY, va="top",
            fontweight="bold")
    bg.text(0.04, 0.035, f"github.com/avashmohanty/{repo}", fontsize=10, color=GREY, family="monospace")
    bg.add_patch(FancyBboxPatch((0.50, 0.075), 0.47, 0.84, boxstyle="round,pad=0.005,rounding_size=0.012",
                                fc="#ffffff", ec="#d5dbe3", lw=1))
    ax = fig.add_axes([0.55, 0.21, 0.40, 0.62])
    draw_chart(ax)
    bg.text(0.735, 0.10, note, fontsize=8, color=GREY, ha="center")
    fig.savefig(path, dpi=100, facecolor=fig.get_facecolor())
    plt.close(fig)

# Created by Avash Mohanty, 2026
