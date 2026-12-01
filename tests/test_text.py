from __future__ import annotations

from agent_web_search.text import (
    DEFAULT_MAX_SNIPPET_CHARS,
    clean_snippet,
    max_snippet_chars,
)


def test_clean_snippet_collapses_excessive_blank_lines_and_spaces():
    raw = "First   line  \n\n\n\nSecond\t\tline   "
    assert clean_snippet(raw) == "First line\n\nSecond line"


def test_clean_snippet_truncates_at_sentence_boundary():
    text = (
        "Alpha sentence is complete here. "
        "Beta sentence continues with many extra words that push it past the limit."
    )
    out = clean_snippet(text, max_chars=55)
    assert out == "Alpha sentence is complete here."
    assert len(out) <= 55


def test_clean_snippet_truncates_at_word_boundary_with_ellipsis():
    text = " ".join(["word"] * 40)
    out = clean_snippet(text, max_chars=50)
    assert out.endswith("...")
    assert len(out) <= 50
    # Must not cut inside "word"
    prefix = out[:-3]
    assert all(part == "word" for part in prefix.split(" "))


def test_max_snippet_chars_reads_env_and_ignores_invalid(monkeypatch):
    monkeypatch.delenv("AGENT_WEB_SEARCH_MAX_SNIPPET_CHARS", raising=False)
    assert max_snippet_chars() == DEFAULT_MAX_SNIPPET_CHARS

    monkeypatch.setenv("AGENT_WEB_SEARCH_MAX_SNIPPET_CHARS", "320")
    assert max_snippet_chars() == 320

    monkeypatch.setenv("AGENT_WEB_SEARCH_MAX_SNIPPET_CHARS", "not-a-number")
    assert max_snippet_chars() == DEFAULT_MAX_SNIPPET_CHARS
