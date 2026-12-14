import sys

import chromadb
from sentence_transformers import SentenceTransformer

from config import CHROMA_PATH, MODEL_NAME

strategy = sys.argv[1] if len(sys.argv) > 1 else "section"
model = SentenceTransformer(MODEL_NAME)
col = chromadb.PersistentClient(path=CHROMA_PATH).get_collection(f"papers_{strategy}")
print(f"Loaded '{strategy}' index with {col.count()} chunks. Type a question, or q to quit.")

while True:
    q = input("\nQuestion> ").strip()
    if q.lower() in ("q", "quit", "exit"):
        break
    if not q:
        continue
    emb = model.encode([q], normalize_embeddings=True).tolist()
    res = col.query(query_embeddings=emb, n_results=5)
    for rank, (doc, meta, dist) in enumerate(
        zip(res["documents"][0], res["metadatas"][0], res["distances"][0]), start=1
    ):
        print(f"\n#{rank}  similarity {1 - dist:.2f}")
        print(f"   {meta['title']} ({meta['year']})")
        print(f"   Section: {meta['section']} | pages {meta['page_start']}-{meta['page_end']}")
        print(f"   {doc[:300].replace(chr(10), ' ')}...")