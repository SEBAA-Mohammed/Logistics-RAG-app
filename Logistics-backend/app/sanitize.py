import re


_TABLE_SEP_RE = re.compile(r"^\s*\|?(?:\s*:?-+:?\s*\|)+\s*:?-+:?\s*\|?\s*$")


def _convert_markdown_tables(text: str) -> str:
    """Convert markdown table rows to 'cell1 - cell2' lines and drop separator rows."""
    lines = text.splitlines()
    out: list[str] = []
    for line in lines:
        stripped = line.strip()
        if _TABLE_SEP_RE.match(stripped):
            continue
        if "|" in stripped and stripped.startswith("|") and stripped.endswith("|"):
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            cells = [c for c in cells if c]
            if cells:
                out.append(" - ".join(cells))
            continue
        out.append(line)
    return "\n".join(out)


def sanitize_answer(text: str) -> str:
    """Strip markdown/HTML formatting so the client receives clean plain text.

    Idempotent and preserves accents, Arabic characters, and [n] citations.
    """
    if not text:
        return ""

    # 1. Remove code fences (```lang ... ```) while keeping inner content
    text = re.sub(r"```[^\n]*\n([\s\S]*?)```", r"\1", text)
    text = re.sub(r"```([\s\S]*?)```", r"\1", text)

    # 2. Remove inline backticks while keeping content
    text = re.sub(r"`([^`]+)`", r"\1", text)

    # 3. Convert markdown links [text](url) -> text (do not touch [1] citations)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)

    # 4. Strip HTML tags
    text = re.sub(r"<[^>]+>", "", text)

    # 5. Convert markdown tables before bullet/hr cleanup
    text = _convert_markdown_tables(text)

    # 6. Remove horizontal rules (---, ***, ___)
    text = re.sub(r"(?m)^\s*(?:[-*_]\s*){3,}$", "", text)

    # 7. Remove heading markers (# Title -> Title)
    text = re.sub(r"(?m)^\s{0,3}#{1,6}\s+", "", text)

    # 8. Remove blockquote markers (> quote -> quote)
    text = re.sub(r"(?m)^\s*(?:>\s*)+", "", text)

    # 9. Convert markdown bullets (-, *, +) to "• "
    text = re.sub(r"(?m)^\s*[-*+]\s+", "• ", text)

    # 10. Normalize numbered lists "1. " to "1) "
    text = re.sub(r"(?m)^(\s*\d+)\.\s+", r"\1) ", text)

    # 11. Remove bold/italic markers (**text**, __text__, *text*, _text_)
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"__(.+?)__", r"\1", text)
    text = re.sub(r"(?<!\w)\*([^*\n]+?)\*(?!\w)", r"\1", text)
    text = re.sub(r"(?<!\w)_([^_\n]+?)_(?!\w)", r"\1", text)

    # 12. Trim trailing spaces per line, collapse 3+ newlines to 2, strip whole text
    lines = [line.rstrip() for line in text.splitlines()]
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def renumber_citations(answer: str, max_source_id: int) -> tuple[str, list[int]]:
    """Renumber valid [n] citations in order of appearance and drop invalid ones.

    Returns (updated_answer, ordered_original_source_ids).
    """
    mapping: dict[int, int] = {}
    ordered_originals: list[int] = []

    def _replace(match: re.Match[str]) -> str:
        orig_id = int(match.group(1))
        if orig_id < 1 or orig_id > max_source_id:
            return ""
        if orig_id not in mapping:
            mapping[orig_id] = len(ordered_originals) + 1
            ordered_originals.append(orig_id)
        return f"[{mapping[orig_id]}]"

    updated = re.sub(r"\[(\d+)\]", _replace, answer)
    # Clean up extra spaces left if an invalid citation was removed
    updated = re.sub(r" {2,}", " ", updated)
    updated = re.sub(r" ([.,;:!?])", r"\1", updated)
    return updated.strip(), ordered_originals
