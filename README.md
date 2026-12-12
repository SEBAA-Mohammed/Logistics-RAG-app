# Logistics RAG App

Logistics RAG App is a bilingual (English and French) logistics assistant for
Moroccan customs and maritime documents. It combines a FastAPI RAG backend,
ChromaDB vector search, and an Expo/React Native mobile chat interface.

## Features

- Retrieves answers from indexed logistics, customs, maritime, port, and trade
  documents.
- Detects English or French questions and answers in the question's language.
- Uses conversation history to resolve follow-up questions.
- Abstains instead of answering when no relevant document context is found.
- Returns grounded answers with document titles, references, pages, and snippets.
- Includes a mobile chat UI with source previews, suggested questions, retry,
  and new-conversation controls.
- Includes RAGAS-based evaluation tooling for answer quality and abstention.

## Project Structure

```text
Logistics-RAG-app/
├── Logistics-backend/       # FastAPI RAG API
│   ├── app/
│   │   ├── main.py          # API routes and lifespan setup
│   │   ├── rag.py           # Retrieval and answer generation
│   │   ├── llm.py           # LiteLLM provider integration
│   │   ├── sanitize.py      # Citation and answer cleanup
│   │   └── schemas.py       # Request and response models
│   ├── data/
│   │   ├── raw/             # Source PDF documents
│   │   ├── manifest.json    # Document metadata
│   │   ├── chroma/          # Persistent local vector index
│   │   └── evaluation/      # Test set and evaluation results
│   ├── scripts/
│   │   ├── ingest.py        # PDF extraction and indexing
│   │   └── evaluate_rag.py  # RAGAS evaluation runner
│   └── tests/
└── Logitics-mobile-app/
    └── mobile/              # Expo/React Native application
```

## How It Works

1. `scripts/ingest.py` extracts text from the PDFs listed in
   `data/manifest.json`.
2. The text is cleaned and split into article or paragraph chunks.
3. `BAAI/bge-m3` embeddings are stored in a persistent ChromaDB collection.
4. A question is embedded and the closest document chunks are retrieved.
5. LiteLLM sends the question and retrieved context to the configured language
   model.
6. The answer is sanitized and checked for supported source citations.
7. The mobile app sends chat requests to the FastAPI `/chat` endpoint.

## Prerequisites

### Backend

- Python 3.10 or newer
- An API key for a provider supported by LiteLLM
- Internet access for downloading the embedding model and making model calls

### Mobile App

- Node.js and npm
- Expo CLI support through `npx expo`
- Android Studio, Xcode, or a web browser for running the app

## Backend Setup

Run all backend commands from `Logistics-backend`.

### 1. Create a virtual environment

Windows PowerShell:

```powershell
cd Logistics-backend
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, use:

```powershell
.venv\Scripts\activate.bat
```

### 2. Configure the environment

Copy the example file:

```powershell
Copy-Item .env.example .env
```

Set at least `LLM_API_KEY` in `.env`. The available settings are:

| Variable | Default | Description |
| --- | --- | --- |
| `LLM_MODEL` | `gemini/gemini-3.5-flash-lite` | LiteLLM model identifier |
| `LLM_API_KEY` | empty | API key for the configured provider |
| `EMBEDDING_MODEL` | `BAAI/bge-m3` | Sentence Transformers embedding model |
| `CHROMA_PATH` | `data/chroma` | Persistent ChromaDB directory |
| `CHROMA_COLLECTION` | `logistics_docs` | ChromaDB collection name |
| `MANIFEST_PATH` | `data/manifest.json` | Indexed document manifest |
| `TOP_K` | `6` | Number of chunks returned during retrieval |
| `MIN_SCORE` | `0.35` | Minimum cosine similarity for a grounded answer |

`LLM_API_KEY` and provider credentials must remain local. Do not commit `.env`
files.

### 3. Build or rebuild the vector index

Place the source PDFs in `data/raw/` and confirm their IDs in
`data/manifest.json`, then run:

```powershell
python scripts\ingest.py
```

The script clears and rebuilds the configured ChromaDB collection, so repeated
runs keep the index synchronized with the current manifests and PDFs.

### 4. Start the API

```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open the interactive API documentation at
`http://localhost:8000/docs`.

## API Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/health` | Returns API status and indexed chunk count |
| `GET` | `/sources` | Lists source metadata from `data/manifest.json` |
| `POST` | `/chat` | Answers a question using retrieval and the configured LLM |

Example chat request:

```json
{
  "question": "What are the obligations of a ship captain?",
  "history": []
}
```

The question is limited to 1,000 characters and conversation history to six
messages. Responses include an answer, grounded status, detected language, and
source citations.

## Mobile App Setup

In a second terminal, run:

```powershell
cd Logitics-mobile-app\mobile
npm install
```

Set `EXPO_PUBLIC_API_URL` to the backend URL reachable from the device or
emulator:

```powershell
$env:EXPO_PUBLIC_API_URL="http://<computer-lan-ip>:8000"
npm start
```

For a persistent local setting, create `.env.local` in `mobile/`:

```env
EXPO_PUBLIC_API_URL=http://<computer-lan-ip>:8000
```

For Android and iOS physical devices, `localhost` refers to the phone or
emulator rather than the development computer. Use the computer's LAN IP and
ensure the backend and device are on the same network. The default API URL is
`http://192.168.1.105:8000`.

Start a target platform:

```powershell
npm run android
npm run ios
npm run web
```

## Evaluation

The backend includes 60 saved RAGAS test cases, with 10 abstention cases.

Validate the test set without making model calls:

```powershell
cd Logistics-backend
python scripts\evaluate_rag.py --validate-only
```

Install evaluation dependencies once:

```powershell
python -m pip install -r requirements-eval.txt
```

Run the evaluation:

```powershell
python scripts\evaluate_rag.py
```

Useful options:

```powershell
python scripts\evaluate_rag.py --limit 3
python scripts\evaluate_rag.py --score-responses data\evaluation\results\<responses.jsonl>
```

Evaluation reports RAGAS faithfulness, context precision/recall, and factual
correctness for answerable cases, plus abstention precision, recall, F1, and
accuracy. It sends questions, contexts, answers, and references to the
configured model provider and may incur API usage.

Responses, scores, and summaries are written under
`Logistics-backend/data/evaluation/results/`.

## Tests

From `Logistics-backend`:

```powershell
python -m unittest tests/test_rag_evaluation.py
```

Some evaluation tests use optional RAGAS dependencies and are skipped when
those dependencies are not installed.

## Technology Stack

- **Backend:** FastAPI, Pydantic, Uvicorn
- **RAG:** ChromaDB, Sentence Transformers, BGE-M3
- **Document processing:** PyMuPDF
- **LLM access:** LiteLLM
- **Evaluation:** RAGAS
- **Mobile:** Expo, React 19, React Native, NativeWind, Tailwind CSS

## License

No project license is specified at the repository root. The mobile directory
contains an Expo MIT license file for the Expo application template.
