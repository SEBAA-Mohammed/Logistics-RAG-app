"""Offline ingestion script: extracts PDFs from data/raw/, chunks, embeds with bge-m3,
and rebuilds the persistent ChromaDB collection.

Usage:
    python scripts/ingest.py
"""

from collections import Counter
import json
import logging
from pathlib import Path
import re
import sys

import chromadb
import pymupdf
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

# Allow running as `python scripts/ingest.py` from repo root
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.config import settings  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

ARTICLE_DOC_IDS = {"data_2", "data_3", "data_5"}
ARTICLE_SPLIT_RE = re.compile(r"^(Article|ARTICLE|Art\.)\s+\d+[\w\s°\-]*", re.MULTILINE)
PAGE_NUM_LINE_RE = re.compile(
    r"^\s*(?:Page\s*\d+(?:\s*(?:/|sur|of)\s*\d+)?|\d+|-\s*\d+\s*-)\s*$",
    re.IGNORECASE,
)
HEADING_RE = re.compile(
    r"^(?:"
    r"(?:CHAPITRE|TITRE|SECTION|PARTIE|SOUS-SECTION|ANNEXE|CHAPTER|PART|BOOK)\b.{0,100}"
    r"|(?:[IVXLC]+|\d+(?:\.\d+)*)[.)\-\s]+[A-ZÀ-ÖØ-Þ].{2,100}"
    r"|[A-ZÀ-ÖØ-Þ0-9][A-ZÀ-ÖØ-Þ0-9\s,'’\-:()]{4,90}"
    r")$"
)


def approx_tokens(text: str) -> int:
    """Fast token estimate (~1.3 tokens per whitespace-delimited word)."""
    return int(len(text.split()) * 1.3)


def _normalize_header_line(line: str) -> str:
    return re.sub(r"\d+", "#", line.strip())


def extract_and_clean_pages(pdf_path: Path) -> list[tuple[int, str]]:
    """Extract text page by page with PyMuPDF, warn on low-text pages, and clean noise."""
    doc = pymupdf.open(pdf_path)
    raw_pages: list[tuple[int, list[str]]] = []

    for idx, page in enumerate(doc, start=1):
        text = page.get_text("text") or ""
        if len(text.strip()) < 50:
            logger.warning("%s page %d has fewer than 50 characters (possible scan).", pdf_path.name, idx)
        lines = [ln.strip() for ln in text.splitlines()]
        raw_pages.append((idx, lines))
    doc.close()

    # Detect repeated headers/footers across pages
    edge_counts: Counter[str] = Counter()
    for _, lines in raw_pages:
        non_empty = [ln for ln in lines if ln]
        edges = set(_normalize_header_line(ln) for ln in (non_empty[:2] + non_empty[-2:]))
        for edge in edges:
            if edge:
                edge_counts[edge] += 1

    min_repeat = max(3, int(len(raw_pages) * 0.3))
    repeated_edges = {edge for edge, cnt in edge_counts.items() if cnt >= min_repeat}

    cleaned_pages: list[tuple[int, str]] = []
    for page_num, lines in raw_pages:
        filtered: list[str] = []
        for i, ln in enumerate(lines):
            if not ln:
                filtered.append("")
                continue
            if PAGE_NUM_LINE_RE.match(ln):
                continue
            if (i < 3 or i >= len(lines) - 3) and _normalize_header_line(ln) in repeated_edges:
                continue
            filtered.append(ln)

        page_text = "\n".join(filtered)
        # Fix hyphenated line breaks
        page_text = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", page_text)
        # Normalize spaces and excessive newlines
        page_text = re.sub(r"[ \t]+", " ", page_text)
        page_text = re.sub(r"\n{3,}", "\n\n", page_text).strip()
        cleaned_pages.append((page_num, page_text))

    return cleaned_pages


def _build_page_index(pages: list[tuple[int, str]]) -> tuple[str, list[tuple[int, int, int]]]:
    """Join pages into one document string and record (start_char, end_char, page_num) spans."""
    parts: list[str] = []
    spans: list[tuple[int, int, int]] = []
    cursor = 0
    for page_num, text in pages:
        if not text:
            continue
        if parts:
            parts.append("\n\n")
            cursor += 2
        start = cursor
        parts.append(text)
        cursor += len(text)
        spans.append((start, cursor, page_num))
    return "".join(parts), spans


def _pages_for_span(start: int, end: int, spans: list[tuple[int, int, int]]) -> tuple[int, int]:
    """Return (page_start, page_end) overlapping [start, end]."""
    overlapping = [p for s, e, p in spans if e >= start and s <= end]
    if not overlapping:
        return (spans[0][2], spans[0][2]) if spans else (1, 1)
    return min(overlapping), max(overlapping)


def _split_long_text_with_overlap(text: str, max_tokens: int, overlap_tokens: int) -> list[str]:
    """Split a long block into word-window chunks with approximate token overlap."""
    words = text.split()
    max_words = max(50, int(max_tokens / 1.3))
    overlap_words = max(10, int(overlap_tokens / 1.3))
    step = max(1, max_words - overlap_words)

    chunks: list[str] = []
    for start in range(0, len(words), step):
        piece = " ".join(words[start : start + max_words]).strip()
        if piece:
            chunks.append(piece)
        if start + max_words >= len(words):
            break
    return chunks


def chunk_by_articles(
    full_text: str, spans: list[tuple[int, int, int]]
) -> list[dict]:
    """Split legal documents on Article headers; sub-split articles over ~800 tokens."""
    matches = list(ARTICLE_SPLIT_RE.finditer(full_text))
    if not matches:
        return []

    chunks: list[dict] = []
    for i, match in enumerate(matches):
        start = match.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(full_text)
        raw_article = full_text[start:end].strip()
        if not raw_article:
            continue

        # Normalize article label (e.g. "Article 47")
        header_line = match.group(0).strip()
        label_match = re.match(r"^(Article|ARTICLE|Art\.)\s+(\d+[\w°\-]*)", header_line)
        article_label = (
            f"Article {label_match.group(2)}" if label_match else header_line[:50]
        )

        page_start, page_end = _pages_for_span(start, end, spans)
        if approx_tokens(raw_article) <= 800:
            chunks.append(
                {
                    "text": raw_article,
                    "article": article_label,
                    "section": "",
                    "page_start": page_start,
                    "page_end": page_end,
                }
            )
        else:
            for part in _split_long_text_with_overlap(raw_article, max_tokens=800, overlap_tokens=100):
                chunks.append(
                    {
                        "text": part,
                        "article": article_label,
                        "section": "",
                        "page_start": page_start,
                        "page_end": page_end,
                    }
                )
    return chunks


def _is_heading(paragraph: str) -> bool:
    line = paragraph.strip()
    if not line or "\n" in line or len(line) > 100 or line.endswith("."):
        return False
    return bool(HEADING_RE.match(line))


def chunk_by_paragraphs(
    full_text: str, spans: list[tuple[int, int, int]]
) -> list[dict]:
    """Split text into ~500-token chunks with ~80-token overlap on paragraph boundaries."""
    paragraphs: list[tuple[str, int, int]] = []
    for m in re.finditer(r"[^\n]+(?:\n[^\n]+)*", full_text):
        para = m.group(0).strip()
        if para:
            paragraphs.append((para, m.start(), m.end()))

    chunks: list[dict] = []
    current_heading = ""
    buf: list[tuple[str, int, int]] = []
    buf_tokens = 0

    def _flush(items: list[tuple[str, int, int]], heading: str) -> None:
        if not items:
            return
        text = "\n\n".join(p for p, _, _ in items)
        p_start, p_end = _pages_for_span(items[0][1], items[-1][2], spans)
        if approx_tokens(text) <= 650:
            chunks.append(
                {
                    "text": text,
                    "article": "",
                    "section": heading,
                    "page_start": p_start,
                    "page_end": p_end,
                }
            )
        else:
            for part in _split_long_text_with_overlap(text, max_tokens=500, overlap_tokens=80):
                chunks.append(
                    {
                        "text": part,
                        "article": "",
                        "section": heading,
                        "page_start": p_start,
                        "page_end": p_end,
                    }
                )

    for para, p_start, p_end in paragraphs:
        if _is_heading(para):
            current_heading = para[:100]

        para_tokens = approx_tokens(para)
        if buf and buf_tokens + para_tokens > 500:
            _flush(buf, current_heading)
            # Keep trailing paragraphs up to ~80 tokens as overlap
            overlap: list[tuple[str, int, int]] = []
            overlap_tokens = 0
            for prev in reversed(buf):
                t = approx_tokens(prev[0])
                if overlap_tokens + t > 80 and overlap:
                    break
                overlap.insert(0, prev)
                overlap_tokens += t
            buf = overlap
            buf_tokens = overlap_tokens

        buf.append((para, p_start, p_end))
        buf_tokens += para_tokens

    _flush(buf, current_heading)
    return chunks


def main() -> None:
    manifest_path = ROOT_DIR / settings.manifest_path
    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest not found at {manifest_path}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = manifest.get("files", [])

    all_ids: list[str] = []
    all_embed_texts: list[str] = []
    all_raw_texts: list[str] = []
    all_metadatas: list[dict] = []
    doc_chunk_counts: dict[str, int] = {}

    for entry in entries:
        doc_id = entry["id"]
        title = entry["title"]
        pdf_path = ROOT_DIR / "data" / "raw" / f"{doc_id}.pdf"
        if not pdf_path.exists():
            logger.warning("Missing PDF for %s at %s, skipping.", doc_id, pdf_path)
            continue

        logger.info("Processing %s (%s)...", doc_id, pdf_path.name)
        pages = extract_and_clean_pages(pdf_path)
        full_text, spans = _build_page_index(pages)

        chunks = []
        if doc_id in ARTICLE_DOC_IDS:
            chunks = chunk_by_articles(full_text, spans)
        if not chunks:
            chunks = chunk_by_paragraphs(full_text, spans)

        domain_str = ", ".join(entry.get("domain", []))
        date_str = str(entry.get("date") or "")
        language = str(entry.get("language") or "fr")

        doc_chunk_counts[doc_id] = len(chunks)
        for idx, ch in enumerate(chunks):
            chunk_id = f"{doc_id}_{idx}"
            ref = ch["article"] or ch["section"]
            prefix = f"[{title} | {ref}] " if ref else f"[{title}] "
            raw_text = ch["text"]

            all_ids.append(chunk_id)
            all_embed_texts.append(prefix + raw_text)
            all_raw_texts.append(raw_text)
            all_metadatas.append(
                {
                    "doc_id": doc_id,
                    "title": title,
                    "date": date_str,
                    "language": language,
                    "domain": domain_str,
                    "article": ch["article"],
                    "section": ch["section"],
                    "page_start": ch["page_start"],
                    "page_end": ch["page_end"],
                    "chunk_id": chunk_id,
                }
            )

    if not all_ids:
        logger.error("No chunks were produced. Aborting.")
        return

    logger.info("Loading embedding model: %s", settings.embedding_model)
    embedder = SentenceTransformer(settings.embedding_model)

    chroma_dir = ROOT_DIR / settings.chroma_path
    chroma_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(chroma_dir))

    # Idempotent rebuild: drop existing collection if present
    existing = [c.name for c in client.list_collections()]
    if settings.chroma_collection in existing:
        client.delete_collection(name=settings.chroma_collection)

    collection = client.create_collection(
        name=settings.chroma_collection,
        metadata={"hnsw:space": "cosine"},
    )

    batch_size = 64
    for start in tqdm(range(0, len(all_ids), batch_size), desc="Embedding & indexing"):
        end = start + batch_size
        embeddings = embedder.encode(
            all_embed_texts[start:end],
            normalize_embeddings=True,
            show_progress_bar=False,
        ).tolist()

        collection.add(
            ids=all_ids[start:end],
            embeddings=embeddings,
            documents=all_raw_texts[start:end],
            metadatas=all_metadatas[start:end],
        )

    avg_len = sum(len(t) for t in all_raw_texts) / len(all_raw_texts)
    print("\n--- Ingestion Complete ---")
    print(f"Documents processed: {len(doc_chunk_counts)}")
    for doc_id, count in doc_chunk_counts.items():
        print(f"  - {doc_id}: {count} chunks")
    print(f"Total chunks: {len(all_ids)}")
    print(f"Average chunk length: {avg_len:.0f} chars")


if __name__ == "__main__":
    main()
