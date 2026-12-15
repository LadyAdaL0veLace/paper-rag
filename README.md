# Paper RAG

A retrieval-augmented generation (RAG) tool for asking questions over research
papers on breast cancer imaging, vision transformers, and explainable AI.
Answers are grounded in retrieved passages and cite their sources.

## Status
Work in progress.
- Day 1: paper download and parsing.
- Day 2: section-aware chunking, noise filtering, bge-small embeddings, Chroma retrieval.
- Day 3: LLM answers with numbered citations and an "I don't know" similarity threshold.
- Next: fixing citation checks, evaluation (retrieval hit rate, chunking comparison), and a Streamlit UI.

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
```

Create a `.env` file in the project root (see `.env.example`) and put your Groq API key in it:

```
LLM_API_KEY=your-key-here
```

Then run:

```bash
python src/rag.py section
```

## How answers are generated
Retrieved chunks are numbered and sent to an LLM with instructions to answer only from them
and cite by number. If the best chunk's similarity is below a threshold, the system answers
"I don't know" without calling the LLM. Answers are checked for citations that don't exist.

## Known limitations
- Section labels come from heading detection and are sometimes wrong (they affect citations, not retrieval).
- Tables and figure text are only partly filtered out.
- The LLM can occasionally add details that are not in the retrieved passages. Answers should be checked against the cited sources.
- Research aid only, not medical advice.