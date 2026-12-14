import json
import sys

import chromadb
from sentence_transformers import SentenceTransformer

from config import CHROMA_PATH, MODEL_NAME

strategy = sys.argv[1] if len(sys.argv) > 1 else "section"
chunks = json.load(open(f"data/chunks_{strategy}.json", encoding="utf-8"))
print(f"{len(chunks)} chunks from strategy '{strategy}'")

model = SentenceTransformer(MODEL_NAME)
embeddings = model.encode(
    [c["text"] for c in chunks],
    batch_size=32,
    show_progress_bar=True,
    normalize_embeddings=True,
)

client = chromadb.PersistentClient(path=CHROMA_PATH)
name = f"papers_{strategy}"
try:
    client.delete_collection(name)       # lets you re-run safely
except Exception:
    pass
col = client.create_collection(name=name, metadata={"hnsw:space": "cosine"})

BATCH = 200
for i in range(0, len(chunks), BATCH):
    batch = chunks[i : i + BATCH]
    col.add(
        ids=[c["chunk_id"] for c in batch],
        embeddings=embeddings[i : i + BATCH].tolist(),
        documents=[c["text"] for c in batch],
        metadatas=[
            {
                "paper_id": c["paper_id"],
                "title": c["title"],
                "year": int(c["year"]),
                "url": c["url"],
                "section": c["section"],
                "page_start": int(c["page_start"]),
                "page_end": int(c["page_end"]),
            }
            for c in batch
        ],
    )

print(f"Stored {col.count()} chunks in collection '{name}'.")