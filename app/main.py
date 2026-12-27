"""Local document Q&A with persisted chunks, offline retrieval and optional generation."""
import os
import sqlite3
from contextlib import asynccontextmanager, contextmanager, closing
from pathlib import Path
from typing import Annotated, Literal
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StringConstraints
from app.retrieval import chunk_text, retrieve
from app import provider

TextTitle=Annotated[str,StringConstraints(strip_whitespace=True,min_length=2,max_length=120)]
DocText=Annotated[str,StringConstraints(strip_whitespace=True,min_length=20,max_length=30000)]
QuestionText=Annotated[str,StringConstraints(strip_whitespace=True,min_length=2,max_length=1000)]

class Document(BaseModel):
    title: TextTitle
    text: DocText

class Question(BaseModel):
    question: QuestionText
    top_k: int=Field(default=3,ge=1,le=5,strict=True)
    mode: Literal["local","openai"]="local"
    consent: bool=False

def create_app(db_path: str | Path | None=None) -> FastAPI:
    db=Path(db_path or os.getenv("KNOWLEDGE_DESK_DB","knowledge.sqlite3"))

    @contextmanager
    def connect():
        with closing(sqlite3.connect(db,timeout=5)) as conn, conn:
            conn.row_factory=sqlite3.Row
            conn.execute("PRAGMA foreign_keys=ON")
            yield conn

    @asynccontextmanager
    async def lifespan(_):
        db.parent.mkdir(parents=True,exist_ok=True)
        with connect() as conn:
            conn.executescript("""
            CREATE TABLE IF NOT EXISTS documents(id INTEGER PRIMARY KEY,title TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS chunks(
              id INTEGER PRIMARY KEY,document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
              chunk_index INTEGER NOT NULL,content TEXT NOT NULL,UNIQUE(document_id,chunk_index));
            """)
        yield

    app=FastAPI(title="KnowledgeDesk AI",version="1.0.0",lifespan=lifespan)

    @app.get("/api/health")
    def health():
        return {"status":"ok","generation_configured":provider.ready()}

    @app.get("/api/documents")
    def documents():
        with connect() as conn:
            return [dict(r) for r in conn.execute("""SELECT d.id,d.title,COUNT(c.id) AS chunks
              FROM documents d LEFT JOIN chunks c ON c.document_id=d.id
              GROUP BY d.id ORDER BY d.id DESC""")]

    @app.post("/api/documents",status_code=201)
    def add(d:Document):
        chunks=chunk_text(d.text)
        with connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            if conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]>=100:
                raise HTTPException(409,"Document limit reached (100). Remove documents before adding more.")
            pid=conn.execute("INSERT INTO documents(title) VALUES(?)",(d.title,)).lastrowid
            conn.executemany("INSERT INTO chunks(document_id,chunk_index,content) VALUES(?,?,?)",
                             [(pid,i,c) for i,c in enumerate(chunks)])
            return {"id":pid,"title":d.title,"chunks":len(chunks)}

    @app.delete("/api/documents/{pid}")
    def remove(pid:int):
        with connect() as conn:
            cur=conn.execute("DELETE FROM documents WHERE id=?",(pid,))
            if not cur.rowcount:
                raise HTTPException(404,"Document not found.")
            return {"deleted":pid}

    @app.post("/api/ask")
    def ask(q:Question):
        if q.mode=="openai" and not q.consent:
            raise HTTPException(400,"Consent is required to send the question and selected passages to OpenAI.")
        if q.mode=="openai" and not provider.ready():
            raise HTTPException(503,"OpenAI mode is not configured.")
        with connect() as conn:
            rows=[dict(r) for r in conn.execute("""SELECT c.document_id,c.chunk_index,c.content,d.title
                FROM chunks c JOIN documents d ON d.id=c.document_id""")]
        sources=retrieve(q.question,rows,q.top_k)
        if not sources:
            return {"answer":"No matching passages found. Add a relevant document or rephrase your question.","sources":[],"mode":q.mode,"grounding":"no_match"}
        if q.mode=="openai":
            try:
                answer=provider.generate(q.question,sources)
            except provider.ProviderUnavailable as exc:
                raise HTTPException(502,str(exc)) from exc
            return {"answer":answer,"sources":sources,"mode":"openai","grounding":"model_generated_unverified"}
        excerpts="\n\n".join(f'[{s["citation"]}] {s["content"]}' for s in sources)
        return {"answer":excerpts,"sources":sources,"mode":"local","grounding":"retrieved_excerpts"}

    app.mount("/",StaticFiles(directory=Path(__file__).parent/"static",html=True),name="ui")
    return app

app=create_app()
