"""decision-relitigation-detector: find decisions that keep getting re-opened."""
from .core import (  # noqa: F401
    Meeting, Segment, parse_meeting, load_meetings, detect, render_markdown, tokenize,
)

__version__ = "0.1.0"

# Created by Avash Mohanty, 2026
