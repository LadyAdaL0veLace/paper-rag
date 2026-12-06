import json
import time
import arxiv
import requests
from pathlib import Path

PDF_DIR = Path("data/pdfs")
PDF_DIR.mkdir(parents=True, exist_ok=True)

QUERIES = [
    'all:"breast cancer" AND all:"vision transformer"',
    'all:"mammography" AND all:"transformer"',
    'all:"breast histopathology" AND all:"deep learning"',
    'all:"breast cancer" AND all:"Grad-CAM"',
    'all:"breast ultrasound" AND all:"explainable"',
]
MAX_PAPERS = 30
PER_QUERY = 8

client = arxiv.Client(page_size=10, delay_seconds=3, num_retries=3)
meta = {}

for q in QUERIES:
    search = arxiv.Search(
        query=q, max_results=PER_QUERY, sort_by=arxiv.SortCriterion.Relevance
    )
    for r in client.results(search):
        if len(meta) >= MAX_PAPERS:
            break
        pid = r.get_short_id().replace("/", "_")
        if pid in meta:
            continue

        pdf_path = PDF_DIR / f"{pid}.pdf"
        try:
            resp = requests.get(r.pdf_url, timeout=60)
            resp.raise_for_status()
            with open(pdf_path, "wb") as f:
                f.write(resp.content)
            time.sleep(3)  # be polite to arXiv
        except Exception as e:
            print(f"Failed {pid}: {e}")
            continue

        meta[pid] = {
            "id": pid,
            "title": r.title,
            "authors": [a.name for a in r.authors][:5],
            "year": r.published.year,
            "url": r.entry_id,
        }
        print(f"[{len(meta)}] {r.title}")

with open("data/metadata.json", "w", encoding="utf-8") as f:
    json.dump(meta, f, indent=2, ensure_ascii=False)

print(f"\nDownloaded {len(meta)} papers.")