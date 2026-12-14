# Paper RAG

A retrieval-augmented generation (RAG) tool for asking questions over research
papers on breast cancer imaging, vision transformers, and explainable AI.
Answers are grounded in retrieved passages and cite their sources.

## Status
Work in progress.
- Day 1: paper download and parsing.
- Day 2: section-aware chunking, noise filtering, bge-small embeddings, Chroma retrieval.
- Next: LLM answer generation with citations, evaluation, and a Streamlit UI.

## Setup
```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python src/download_papers.py
python src/prune_metadata.py
python src/chunk_papers.py
python src/build_index.py section
python src/build_index.py fixed
python src/search.py section
```

## Known limitations
- Section labels come from heading detection and are sometimes wrong (they affect citations, not retrieval).
- Tables and figure text are only partly filtered out.