---
title: DocuBot
sdk: docker
app_port: 7860
---

# DocuBot

**[Try the live demo on Hugging Face Spaces](https://huggingface.co/spaces/Ria7013/DocuBot)**

The demo searches for matching words and quotes passages directly in your browser. Your PDFs stay on your device. The full app below uses FastAPI and FAISS, with optional OpenAI embeddings and answers.

Ask questions across up to eight text PDFs in one collection. Open a citation to read its passage or expand all four retrieval results to inspect scores. Try the built-in team guide before uploading files.

## Run on Windows

Use Python 3.14, Node 24 and pnpm 11. From the project folder run

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
pnpm install --frozen-lockfile
pnpm run build
.venv/Scripts/python -m uvicorn main:app --host 127.0.0.1 --port 7860
```

Open http://127.0.0.1:7860. For frontend development run the backend on 8000 and use `pnpm dev`. Rebuild after UI edits.

## Modes and data

Without credentials the app hashes unique keywords into normalized sparse-feature vectors and quotes a sentence when at least 75% of question terms match. It works best with the exact vocabulary in the PDF. A related sentence may still fail to answer a question.

To enable OpenAI, copy .env.example to .env, set OPENAI_API_KEY and restart. This sends extracted text and questions to OpenAI for text-embedding-3-small and gpt-4o-mini. Usage incurs charges. The example USD rates per million tokens are configurable estimates. Query costs include question embedding and generation, excluding file indexing. Uvicorn logs latency, estimated cost and answer status without logging question text.

PyMuPDF extracts pages individually. LangChain splits each page with 60 tokens of target overlap, counting words and punctuation as tokens. FAISS ranks normalized vectors by inner product. The local and OpenAI minimum scores are 0.045 and 0.30 respectively. Below threshold the response is “I don't know.” Generated answers require valid source numbers and matching verbatim quotes. This checks provenance, not logical entailment. Verify important claims. Questions are independent, so include relevant context each time.

Files must be unlocked, with readable text, at most 300 pages each, 25 MB combined, 600,000 extracted characters and 600 chunks. OCR is external. New chat keeps the collection. Clear documents removes it. One worker stores up to 16 collections in memory, evicting oldest first. Access expires after an hour and expired entries are pruned on subsequent requests. Reloading loses the browser's collection ID.

## Tests and evaluation

```powershell
.venv/Scripts/python -m pytest -s -q
.venv/Scripts/python benchmark.py
```

Tests run offline with simulated OpenAI calls. The benchmark generates a six-page synthetic PDF with filler around team policies and 20 known answers. See results.json for the measured local run. Hit@4 requires the expected page and answer substring in the top four. Expected-answer match approximates relevance. Supported-extract rate counts answers copied from a cited chunk. Neither metric evaluates semantic accuracy. The smallest size wins quality ties. Set CHUNK_SIZE in .env to override 300. Evaluate representative PDFs before relying on these thresholds.

## Deployment

Build with `docker build -t docubot .` and start with `docker run --rm -p 127.0.0.1:7860:7860 docubot`. For OpenAI add `--env-file .env` before the image name.

For a private Hugging Face Docker Space, upload the tracked project files including this README and Dockerfile. Configure OPENAI_API_KEY as a Space secret if desired. Never upload .env. Verify the sample guide and an unrelated question on the deployed URL. This single-process demo has no login or per-user spending controls. Add authentication, upload limits at the proxy and rate limiting before public use.

## Résumé description

Built a React and FastAPI PDF assistant using PyMuPDF, LangChain, FAISS and OpenAI with page-level citations, evidence checks and a 20-question retrieval benchmark.

