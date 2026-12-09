"""Strip markdown the AI sometimes adds (**bold**, *italic*, __x__, `code`, "# ", "* " bullets).

Applied to what the AI writes (extracted field values, translations), never to source_quote:
that must stay word for word from the discharge summary. Drug names and doses keep every
letter and digit; only the markdown symbols around them go.
"""
import re

_PAIRS = re.compile(r"(\*\*|__|\*|`)(?=\S)(.+?)(?<=\S)\1")
_LINE_MARKS = re.compile(r"^\s*(?:#{1,6}\s+|[*\-•]\s+)", re.M)


def strip_markdown(text):
    if not isinstance(text, str) or not text:
        return text
    out = text
    for _ in range(3):  # nested, e.g. ***x***
        new = _PAIRS.sub(r"\2", out)
        if new == out:
            break
        out = new
    out = _LINE_MARKS.sub("", out)
    out = out.replace("**", "").replace("__", "")
    return re.sub(r"[ \t]{2,}", " ", out).strip()


def clean_fields(value):
    """strip_markdown on every string inside a fields dict / list."""
    if isinstance(value, str):
        return strip_markdown(value)
    if isinstance(value, list):
        return [clean_fields(v) for v in value]
    if isinstance(value, dict):
        return {k: clean_fields(v) for k, v in value.items()}
    return value
