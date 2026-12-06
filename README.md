# Paper RAG

A retrieval-augmented generation (RAG) tool for asking questions over research
papers on breast cancer imaging, vision transformers, and explainable AI.
Answers are grounded in retrieved passages and cite their sources.

## Status
Work in progress. Day 1 complete: data download and parsing.

## Setup
```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install pymupdf arxiv requests
python src/download_papers.py
python src/prune_metadata.py
python src/parse_papers.py
```
