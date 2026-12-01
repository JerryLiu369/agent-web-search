from __future__ import annotations

import math
import os
import re

DEFAULT_MAX_SNIPPET_CHARS = 600
MAX_SNIPPET_CHARS_ENV = "AGENT_WEB_SEARCH_MAX_SNIPPET_CHARS"

_HORIZONTAL_WS_RE = re.compile(r"[ \t]+")
_EXCESS_NEWLINES_RE = re.compile(r"\n{3,}")
_SENTENCE_END_RE = re.compile(r"[.!?。\uff01\uff1f](?=\s|$)")


def max_snippet_chars(explicit: int | None = None) -> int:
    """Resolve the configured maximum snippet length in characters."""
    if explicit is not None and explicit > 0:
        return explicit
    raw = os.getenv(MAX_SNIPPET_CHARS_ENV, "").strip()
    if raw:
        try:
            parsed = float(raw)
        except ValueError:
            parsed = math.nan
        if math.isfinite(parsed) and parsed >= 1:
            return int(parsed)
    return DEFAULT_MAX_SNIPPET_CHARS


def normalize_snippet(text: str) -> str:
    """Normalize line endings, horizontal whitespace, and excessive blank lines."""
    if not text:
        return ""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [
        _HORIZONTAL_WS_RE.sub(" ", line).strip() for line in normalized.split("\n")
    ]
    collapsed = _EXCESS_NEWLINES_RE.sub("\n\n", "\n".join(lines))
    return collapsed.strip()


def clean_snippet(text: str, max_chars: int | None = None) -> str:
    """Normalize a snippet and truncate cleanly on a sentence or word boundary."""
    cleaned = normalize_snippet(text)
    limit = max_snippet_chars(max_chars)
    if not cleaned or len(cleaned) <= limit:
        return cleaned
    if limit <= 3:
        return cleaned[:limit]

    budget = limit - 3
    window = cleaned[:budget]

    # Prefer ending on a complete sentence if one appears in the latter half.
    min_sentence_idx = int(budget * 0.5)
    sentence_cut = -1
    for match in _SENTENCE_END_RE.finditer(window):
        if match.end() >= min_sentence_idx:
            sentence_cut = match.end()
    if sentence_cut > 0:
        return window[:sentence_cut].rstrip()

    # Otherwise cut on the last whitespace boundary so we never split a word.
    min_word_idx = int(budget * 0.4)
    ws_cut = max(window.rfind(" "), window.rfind("\n"), window.rfind("\t"))
    if ws_cut >= min_word_idx:
        trimmed = window[:ws_cut].rstrip(" ,;:-")
        if trimmed:
            return f"{trimmed}..."

    return f"{window.rstrip()}..."
