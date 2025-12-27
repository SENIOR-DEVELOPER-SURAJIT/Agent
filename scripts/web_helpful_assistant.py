"""Simple FastAPI web UI to call the helpful_assistant agent tools.

Run with:
    .venv/Scripts/python.exe scripts/web_helpful_assistant.py

Then open http://127.0.0.1:8000/ in your browser.
"""
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn

from agent_starter_pack.agents.helpful_assistant.app import app as agent_app
from agent_starter_pack.rag import store, embedding_index, Passage
from agent_starter_pack.ingest import parse_file
from agent_starter_pack.embeddings import EmbeddingsClient, EmbeddingsError
import numpy as np
import openai as _openai
import uuid
import os
from fastapi import UploadFile, File

api = FastAPI(title="helpful_assistant UI")

# Serve a small static front-end
api.mount("/static", StaticFiles(directory="scripts/static"), name="static")
templates = Jinja2Templates(directory="scripts/static")

@api.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@api.post("/call")
async def call_tool(tool: str = Form(...), arg: str = Form("")):
    agent = agent_app.root_agent
    tools_map = {"weather": 0, "time": 1, "echo": 2}
    if tool not in tools_map:
        return JSONResponse({"error": "unknown tool"}, status_code=400)
    idx = tools_map[tool]
    try:
        result = agent.tools[idx](arg)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)
    return JSONResponse({"result": result})


@api.get("/agent")
async def agent_info():
    agent = agent_app.root_agent
    return JSONResponse({"name": agent.name, "description": getattr(agent, "instruction", ""), "tools": [t.__name__ for t in getattr(agent, "tools", [])]})


@api.post('/documents/upload')
async def upload_doc(file: UploadFile = File(...)):
    content = await file.read()
    # parse file according to extension
    try:
        text, meta = parse_file(content, file.filename)
    except Exception as e:
        return JSONResponse({'error': f'Failed to parse file: {str(e)}'}, status_code=400)
    doc_id = str(uuid.uuid4())
    os.makedirs('data/docs', exist_ok=True)
    path = os.path.join('data/docs', f"{doc_id}.txt")
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)
    # chunk and add passages to store so we can reference by index
    chunk_size = 800
    chunks = [text[i:i+chunk_size] for i in range(0, len(text), chunk_size)]
    start_idx = len(store.passages)
    for c in chunks:
        store.passages.append(Passage(doc_id=doc_id, text=c, meta={'filename': file.filename, **meta}))
    store._recompute()

    # attempt to compute embeddings and add to embedding index
    try:
        emb = EmbeddingsClient()
        vectors = emb.embed_texts(chunks)
        arr = np.array(vectors, dtype='float32')
        ids = [f"p{start_idx + i}" for i in range(len(chunks))]
        embedding_index.add(arr, ids)
        indexed = True
    except EmbeddingsError:
        indexed = False

    return JSONResponse({'doc_id': doc_id, 'filename': file.filename})


@api.get('/search')
async def search(q: str, k: int = 5):
    # prefer embedding-based search if index has vectors
    if embedding_index.vectors is not None:
        try:
            emb = EmbeddingsClient()
            qv = np.array(emb.embed_texts([q]), dtype='float32')[0]
            hits = embedding_index.search(qv, k)
            out = []
            for hid, score in hits:
                if hid.startswith('p'):
                    idx = int(hid[1:])
                    p = store.passages[idx]
                    out.append({'doc_id': p.doc_id, 'text': p.text, 'score': score, 'meta': p.meta})
            return JSONResponse({'results': out})
        except EmbeddingsError:
            pass
    # fallback to TF-IDF
    results = store.search(q, k)
    out = [{'doc_id': p.doc_id, 'text': p.text, 'score': s, 'meta': p.meta} for p, s in results]
    return JSONResponse({'results': out})


@api.post('/ask')
async def ask(q: str = Form(...), k: int = Form(5)):
    # semantic retrieval path
    retrieved = []
    if embedding_index.vectors is not None:
        try:
            emb = EmbeddingsClient()
            qv = np.array(emb.embed_texts([q]), dtype='float32')[0]
            hits = embedding_index.search(qv, int(k))
            for hid, score in hits:
                if hid.startswith('p'):
                    idx = int(hid[1:])
                    p = store.passages[idx]
                    retrieved.append((p, score))
        except EmbeddingsError:
            pass

    # fallback to TF-IDF if no retrieved
    if not retrieved:
        results = store.search(q, int(k))
        retrieved = results

    if not retrieved:
        return JSONResponse({'answer': "I couldn't find anything relevant."})

    # Synthesize: attempt to call OpenAI/chat model if available, else concatenate
    docs_text = '\n\n'.join([p.text for p, _ in retrieved])
    answer = None
    try:
        key = _openai.api_key if hasattr(_openai, 'api_key') else None
        if key or _openai.api_key:
            system = "You are a helpful assistant. Use the provided passages to answer concisely and cite sources."
            messages = [{'role': 'system', 'content': system}, {'role': 'user', 'content': f'Question: {q}\n\nPassages:\n{docs_text}\n\nAnswer concisely with sources.'}]
            resp = _openai.ChatCompletion.create(model=os.environ.get('OPENAI_CHAT_MODEL', 'gpt-3.5-turbo'), messages=messages, max_tokens=300)
            answer = resp.choices[0].message.content
    except Exception:
        answer = None

    if not answer:
        answer = f"Retrieved {len(retrieved)} passages:\n\n{docs_text}"

    return JSONResponse({'answer': answer, 'retrieved': [{'doc_id': p.doc_id, 'score': s, 'meta': p.meta} for p, s in retrieved]})


@api.post('/index/save')
async def index_save(name: str = Form('main')):
    path = os.path.join('data', 'indices', name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        embedding_index.save(path)
        return JSONResponse({'saved': True, 'path': path})
    except Exception as e:
        return JSONResponse({'saved': False, 'error': str(e)}, status_code=500)


@api.post('/index/load')
async def index_load(name: str = Form('main')):
    path = os.path.join('data', 'indices', name)
    try:
        ok = embedding_index.load(path)
        return JSONResponse({'loaded': bool(ok), 'path': path})
    except Exception as e:
        return JSONResponse({'loaded': False, 'error': str(e)}, status_code=500)


@api.get('/documents/list')
async def documents_list():
    docs = {}
    for p in store.passages:
        docs.setdefault(p.doc_id, {'count': 0, 'meta': p.meta})
        docs[p.doc_id]['count'] += 1
    out = [{'doc_id': k, 'count': v['count'], 'meta': v['meta']} for k, v in docs.items()]
    return JSONResponse({'documents': out})


@api.post('/documents/delete')
async def documents_delete(doc_id: str = Form(...)):
    before = len(store.passages)
    store.passages = [p for p in store.passages if p.doc_id != doc_id]
    store._recompute()
    # attempt to remove file
    try:
        path = os.path.join('data', 'docs', f"{doc_id}.txt")
        if os.path.exists(path):
            os.remove(path)
    except Exception:
        pass
    # try to rebuild embedding index if embeddings available
    rebuilt = False
    try:
        from agent_starter_pack.embeddings import EmbeddingsClient, EmbeddingsError
        emb = EmbeddingsClient()
        chunks = [p.text for p in store.passages]
        if chunks:
            vecs = np.array(emb.embed_texts(chunks), dtype='float32')
            ids = [f"p{i}" for i in range(len(chunks))]
            # reset embedding_index
            embedding_index.__init__(dim=vecs.shape[1])
            embedding_index.add(vecs, ids)
        else:
            embedding_index.__init__()
        rebuilt = True
    except Exception:
        rebuilt = False

    return JSONResponse({'deleted': before - len(store.passages), 'rebuilt': rebuilt})

if __name__ == "__main__":
    uvicorn.run(api, host="127.0.0.1", port=8000)
