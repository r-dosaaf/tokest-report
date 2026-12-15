"""Pluggable token count heuristics.

Every heuristic takes raw text and returns an integer estimate. The registry
keeps the CLI honest: a new model is one function plus one registry entry.
"""

from __future__ import annotations

import math
import re
from typing import Callable, Dict, List

_WORD_RE = re.compile(r"[A-Za-z0-9_]+|[^\sA-Za-z0-9_]")


def chars_over_four(text: str) -> int:
    """Plain four-characters-per-token rule."""
    return max(1, math.ceil(len(text) / 4))


def word_pieces(text: str) -> int:
    """Count word pieces and apply a 1.3 multiplier."""
    pieces = len(_WORD_RE.findall(text))
    return max(1, math.ceil(pieces * 1.3))


def heuristic_v1(text: str) -> int:
    """Blend character density, word pieces and a per-line penalty."""
    density = 0.65 * (len(text) / 4.0)
    pieces = len(_WORD_RE.findall(text))
    spread = 0.35 * pieces * 1.3
    lines = text.count("\n") + 1
    return max(1, math.ceil(density + spread + lines * 0.5))


HEURISTICS: Dict[str, Callable[[str], int]] = {
    "heuristic-v1": heuristic_v1,
    "chars4": chars_over_four,
    "words": word_pieces,
}


def get_heuristic(name: str) -> Callable[[str], int]:
    """Return the heuristic registered under name."""
    try:
        return HEURISTICS[name]
    except KeyError:
        raise KeyError(f"unknown model: {name}") from None


def available_models() -> List[str]:
    """Sorted list of registered model names."""
    return sorted(HEURISTICS)
