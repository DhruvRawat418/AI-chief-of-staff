"""Retrieve local evidence with lexical search or Chroma embeddings."""
import re
from pathlib import Path
from threading import Lock

DOCS = Path(__file__).resolve().parent / "project_docs"
_lock = Lock()


def documents(folder=DOCS):
    return {p.name: text for p in sorted(folder.glob("*.txt"))
            if (text := p.read_text(encoding="utf-8").strip())}


def keywords(text):
    return {word for word in re.findall(r"[a-z0-9]+", text.lower()) if len(word) >= 3}


def lexical_search(docs, query):
    terms = keywords(query)
    scores = {}
    for name, text in docs.items():
        title = keywords(text.splitlines()[0])
        scores[name] = 3 * len(title & terms) + len(keywords(text) & terms)
    return sorted((key for key in scores if scores[key]), key=lambda key: (-scores[key], key))[:3]


def sync_index(collection, docs):
    previous = collection.get(include=["documents"])
    old = dict(zip(previous["ids"], previous["documents"]))
    removed = sorted(old.keys() - docs.keys())
    if removed:
        collection.delete(ids=removed)
    changed = [name for name in docs if docs[name] != old.get(name)]
    if changed:
        collection.upsert(ids=changed, documents=[docs[name] for name in changed])


def vector_search(docs, query):
    import chromadb

    with _lock:
        client = chromadb.PersistentClient(path=str(DOCS.parent / "chroma_db"))
        collection = client.get_or_create_collection(name="project_memory")
        sync_index(collection, docs)
        if not docs:
            return []
        return collection.query(query_texts=[query], n_results=min(3, len(docs)))["ids"][0]


def hybrid_search(docs, query):
    """Keep exact title references ahead of semantic matches for task queries."""
    task = query.split()[0] if query.split() else ""
    matches = []
    if re.fullmatch(r"T[0-9]+", task, re.I):
        matches = [name for name in docs if task.lower() in keywords(docs[name].splitlines()[0])]
    semantic = vector_search(docs, query)
    return list(dict.fromkeys(matches + semantic))[:3]
