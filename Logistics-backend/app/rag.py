import logging
import re
from typing import Any, Literal

import chromadb
from sentence_transformers import SentenceTransformer

from app.config import settings
from app.llm import call_llm
from app.sanitize import renumber_citations, sanitize_answer
from app.schemas import ChatMessage, ChatResponse, SourceItem

logger = logging.getLogger(__name__)

NOT_FOUND_MESSAGES: dict[Literal["fr", "en"], str] = {
    "en": "I couldn't find this in my documents.",
    "fr": "Je n'ai pas trouvé cette information dans mes documents.",
}

_FRENCH_CHARS_RE = re.compile(r"[éèêëàâäîïôöùûüçœæ]", re.IGNORECASE)
_FRENCH_WORDS = {
    "le", "la", "les", "un", "une", "des", "du", "de", "dans", "pour", "avec",
    "sur", "par", "est", "sont", "quel", "quelle", "quels", "quelles", "que",
    "qui", "quoi", "comment", "pourquoi", "quand", "où", "combien", "douane",
    "navire", "port", "loi", "article", "capitaine", "marchandise", "obligations",
}
_ENGLISH_WORDS = {
    "the", "a", "an", "is", "are", "was", "were", "what", "which", "who",
    "whom", "whose", "how", "why", "when", "where", "does", "do", "did",
    "can", "could", "should", "would", "about", "from", "with", "under",
    "trade", "agreement", "customs", "vessel", "ship", "port", "rules", "say",
}

SYSTEM_PROMPT = """You are the Intelligent Logistics Assistant for a Moroccan logistics company.
Follow these rules strictly:
- Answer ONLY from the provided context. Never use general or outside knowledge.
- If the context does not contain enough information to answer, reply with the single token: NOT_COVERED
- Cite sources using [1], [2], etc. placed immediately after the claims they support.
- Answer in the language of the user's question ({language_name}), even if the context sources are in another language.
- Be concise (max ~200 words). Use short sentences and simple numbered steps ("1)", "2)") for procedures.
- PLAIN TEXT ONLY: no markdown, no headings (#), no bold (**), no italics (*), no tables.
- Never invent article numbers, dates, or figures. Quote an article number only if it appears verbatim in the context."""


def detect_language(text: str) -> Literal["fr", "en"]:
    """Detect whether the question is French or English using a lightweight heuristic."""
    if _FRENCH_CHARS_RE.search(text):
        return "fr"
    if re.search(r"\b(?:d'|l'|qu'|n'|s'|c'|j')\w+", text, re.IGNORECASE):
        return "fr"

    tokens = re.findall(r"[a-zA-Z]+", text.lower())
    fr_score = sum(1 for t in tokens if t in _FRENCH_WORDS)
    en_score = sum(1 for t in tokens if t in _ENGLISH_WORDS)

    if fr_score > en_score:
        return "fr"
    return "en"


def _rewrite_followup(question: str, history: list[ChatMessage]) -> str:
    """Rewrite a follow-up question into a standalone search query using recent history."""
    recent = history[-4:]
    history_text = "\n".join(f"{m.role}: {m.content}" for m in recent)
    messages = [
        {
            "role": "system",
            "content": (
                "Rewrite the user's latest question into a single standalone question in the same "
                "language, resolving any pronouns or references from the conversation history. "
                "Output ONLY the rewritten question, nothing else."
            ),
        },
        {
            "role": "user",
            "content": f"History:\n{history_text}\n\nLatest question: {question}",
        },
    ]
    rewritten = call_llm(messages, temperature=0.0, timeout=15, num_retries=1, max_tokens=150)
    return rewritten or question


class RagEngine:
    """Holds the embedding model and Chroma collection loaded once at startup."""

    def __init__(self, embedder: SentenceTransformer, collection: chromadb.Collection) -> None:
        self.embedder = embedder
        self.collection = collection

    @classmethod
    def from_settings(cls) -> "RagEngine":
        logger.info("Loading embedding model: %s", settings.embedding_model)
        embedder = SentenceTransformer(settings.embedding_model)

        logger.info("Connecting to ChromaDB at: %s", settings.chroma_path)
        client = chromadb.PersistentClient(path=settings.chroma_path)
        collection = client.get_or_create_collection(
            name=settings.chroma_collection,
            metadata={"hnsw:space": "cosine"},
        )
        return cls(embedder=embedder, collection=collection)

    def chunk_count(self) -> int:
        return self.collection.count()

    def answer(self, question: str, history: list[ChatMessage]) -> ChatResponse:
        response, _ = self.answer_with_context(question, history)
        return response

    def answer_with_context(
        self, question: str, history: list[ChatMessage]
    ) -> tuple[ChatResponse, list[str]]:
        lang = detect_language(question)

        # Rewrite follow-up questions only when history is non-empty
        search_query = _rewrite_followup(question, history) if history else question

        query_embedding = self.embedder.encode(
            [search_query],
            normalize_embeddings=True,
        )[0].tolist()

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=settings.top_k,
            include=["documents", "metadatas", "distances"],
        )

        docs: list[str] = (results.get("documents") or [[]])[0]
        metas: list[dict[str, Any]] = (results.get("metadatas") or [[]])[0]
        distances: list[float] = (results.get("distances") or [[]])[0]

        if not docs or not distances:
            return (
                ChatResponse(
                    answer=NOT_FOUND_MESSAGES[lang],
                    grounded=False,
                    language=lang,
                    sources=[],
                ),
                [],
            )

        # Chroma cosine distance = 1 - cosine_similarity
        similarities = [max(0.0, min(1.0, 1.0 - float(d))) for d in distances]
        best_score = max(similarities)

        if best_score < settings.min_score:
            return (
                ChatResponse(
                    answer=NOT_FOUND_MESSAGES[lang],
                    grounded=False,
                    language=lang,
                    sources=[],
                ),
                [],
            )

        # Build numbered context blocks
        context_blocks: list[str] = []
        raw_sources: list[SourceItem] = []

        for idx, (doc_text, meta) in enumerate(zip(docs, metas), start=1):
            title = str(meta.get("title") or "Document")
            article = str(meta.get("article") or "").strip()
            section = str(meta.get("section") or "").strip()
            reference = article or section or None
            page = meta.get("page_start")
            page_int = int(page) if page is not None else None
            date_val = str(meta.get("date") or "").strip() or None

            ref_part = f" - {reference}" if reference else ""
            page_part = f", page {page_int}" if page_int is not None else ""
            context_blocks.append(f"[{idx}] {title}{ref_part}{page_part}: {doc_text}")

            snippet = doc_text[:300].strip()
            raw_sources.append(
                SourceItem(
                    id=idx,
                    title=title,
                    reference=reference,
                    page=page_int,
                    date=date_val,
                    snippet=snippet,
                )
            )

        language_name = "French" if lang == "fr" else "English"
        messages: list[dict[str, str]] = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT.format(language_name=language_name),
            }
        ]

        # Include last history turns for conversational continuity
        for msg in history[-4:]:
            messages.append({"role": msg.role, "content": msg.content})

        context_str = "\n\n".join(context_blocks)
        messages.append(
            {
                "role": "user",
                "content": f"Context:\n{context_str}\n\nQuestion: {question}",
            }
        )

        raw_answer = call_llm(messages, temperature=0.1, timeout=30, num_retries=2)
        cleaned = sanitize_answer(raw_answer)

        if not cleaned or "NOT_COVERED" in cleaned:
            return (
                ChatResponse(
                    answer=NOT_FOUND_MESSAGES[lang],
                    grounded=False,
                    language=lang,
                    sources=[],
                ),
                context_blocks,
            )

        final_answer, used_original_ids = renumber_citations(cleaned, len(raw_sources))

        final_sources: list[SourceItem] = []
        for new_id, orig_id in enumerate(used_original_ids, start=1):
            src = raw_sources[orig_id - 1]
            final_sources.append(src.model_copy(update={"id": new_id}))

        return (
            ChatResponse(
                answer=final_answer,
                grounded=True,
                language=lang,
                sources=final_sources,
            ),
            context_blocks,
        )
