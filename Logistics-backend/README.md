# Intelligent Logistics Assistant - Backend

RAG chatbot backend for a Moroccan logistics company, built with FastAPI, ChromaDB, `BAAI/bge-m3`, PyMuPDF, and LiteLLM.

## 1. Install

```bash
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and set your `LLM_API_KEY` (e.g. from Google AI Studio with `LLM_MODEL=gemini/gemini-3.5-flash-lite`):

```bash
cp .env.example .env
```

## 2. Ingest Documents

Place your PDFs in `data/raw/` (`data_1.pdf` .. `data_5.pdf`) matching `data/manifest.json`, then run:

```bash
python scripts/ingest.py
```

Re-running `scripts/ingest.py` is idempotent and rebuilds the ChromaDB collection.

## 3. Run Server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Endpoints

- `GET /health` -> `{"status": "ok", "chunks": <int>}`
- `GET /sources` -> list of indexed documents from `data/manifest.json`
- `POST /chat` -> `{"question": "...", "history": [...]}`

## 4. Evaluate the RAG Pipeline

The saved RAGAS test set is at `data/evaluation/ragas_testset.jsonl`. Validate it
without calling any models:

```bash
python scripts/evaluate_rag.py --validate-only
```

Install the evaluation-only dependencies once:

```bash
python -m pip install -r requirements-eval.txt
```

Run the full evaluation:

```bash
python scripts/evaluate_rag.py
```

If response collection completed but scoring failed, reuse the saved response
JSONL without running retrieval and generation again:

```bash
python scripts/evaluate_rag.py --score-responses data/evaluation/results/ragas_responses_<timestamp>.jsonl
```

This still makes RAGAS evaluator calls to the configured model provider.
Metric errors are raised instead of being silently written as blank scores.
Requests are throttled to 15 per minute to stay within the Gemini free-tier
rate limit.

The evaluator runs questions through the same retrieval and answer path as the
API. It applies RAGAS faithfulness, context precision/recall, and factual
correctness to answerable cases, and reports abstention precision/recall/F1
separately for the out-of-corpus cases. Use `--limit 3` for a smaller trial.
Model calls use `LLM_MODEL` and `LLM_API_KEY` from `.env`; evaluation sends
questions, retrieved contexts, generated answers, and references to that
provider and may incur API charges. Timestamped response JSONL, per-sample score
CSV, and summary JSON files are written under `data/evaluation/results/`.
