import json
import logging
import os
import secrets
import time
from pathlib import Path
from threading import Lock

from fastapi.responses import Response
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, HTTPException, Header
from fastapi.staticfiles import StaticFiles
from openai import OpenAI, OpenAIError
from pydantic import BaseModel, Field

from rag import Library, extract, pymupdf

load_dotenv()
app = FastAPI(title="DocuBot")
client = OpenAI(timeout=40, max_retries=1) if os.getenv("OPENAI_API_KEY") else None
libraries = {}
lock = Lock()
log = logging.getLogger("uvicorn.error")


def prune():
    for key, (expires, _) in list(libraries.items()):
        if expires <= time.monotonic():
            del libraries[key]


@app.get("/api/status")
def status():
    with lock:
        prune()
    return {"mode": "OpenAI" if client else "Local extracts"}


@app.post("/api/documents")
def upload(files: list[UploadFile]):
    if not 1 <= len(files) <= 8:
        raise HTTPException(400, "Choose up to eight PDFs.")
    pages = []
    remaining = 25 * 1024**2
    names = set()
    for file in files:
        name = file.filename
        if not name or name in names or not name.lower().endswith(".pdf"):
            raise HTTPException(400, "Choose PDFs with distinct filenames.")
        names.add(name)
        data = file.file.read(remaining+1)
        remaining -= len(data)
        if remaining < 0:
            raise HTTPException(413, "Choose files totaling 25 MB or less.")
        try:
            pages.extend(extract(name, data))
        except ValueError as exc:
            raise HTTPException(400, str(exc))
        except (RuntimeError, pymupdf.FileDataError):
            raise HTTPException(400, "Cannot read this PDF.")
        if sum(len(p.text) for p in pages) > 600000:
            raise HTTPException(413, "Too much text. Try fewer pages.")
    try:
        library = Library(pages, int(os.getenv("CHUNK_SIZE", "300")), client)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except OpenAIError:
        raise HTTPException(502, "Embedding failed. Check your API key and quota.")
    key = secrets.token_urlsafe()
    with lock:
        prune()
        if len(libraries) >= 16:
            libraries.pop(next(iter(libraries)))
        libraries[key] = time.monotonic()+3600, library
    return dict(id=key, pages=len(pages), chunks=len(library.parts))


class Query(BaseModel):
    id: str
    question: str = Field(min_length=1, max_length=1500)


@app.delete("/api/documents")
def clear(id: str = Header(alias="X-Collection")):
    with lock:
        libraries.pop(id, None)
    return {"cleared": True}


@app.post("/api/ask")
def ask(q: Query):
    start = time.perf_counter()
    with lock:
        prune()
        if q.id not in libraries:
            raise HTTPException(404, "Collection expired. Upload your PDFs again.")
        library = libraries[q.id][1]
    try:
        result = library.answer(q.question)
    except OpenAIError:
        raise HTTPException(502, "OpenAI request failed. Check your API key and quota.")
    tokens = result.pop("embedding_tokens")
    cost = (tokens * float(os.getenv("EMBED_RATE", ".02")) +
            result["input_tokens"] * float(os.getenv("INPUT_RATE", ".15")) +
            result["output_tokens"] * float(os.getenv("OUTPUT_RATE", ".60"))) / 1e6
    metrics = dict(latency_ms=round(1000*(time.perf_counter()-start), 1),
                   estimated_usd=round(cost, 9), answered=bool(result["citations"]))
    log.info("query %s", json.dumps(metrics))
    return {**result, **metrics}


@app.get("/api/sample")
def sample_pdf():
    from benchmark import sample
    return Response(sample(), media_type="application/pdf")


if Path("dist").exists():
    app.mount("/", StaticFiles(directory="dist", html=True))

