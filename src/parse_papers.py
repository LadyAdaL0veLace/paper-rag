import json
import re
import fitz  # PyMuPDF
from pathlib import Path

PDF_DIR = Path("data/pdfs")
CLEAN_DIR = Path("data/clean")
CLEAN_DIR.mkdir(parents=True, exist_ok=True)

REF_HEADING = re.compile(r"^\s*(\d+\.?\s*)?(references|bibliography)\s*$", re.I)

def clean_page_text(text: str) -> str:
    text = re.sub(r"-\n(\w)", r"\1", text)   # join hyphenated words
    lines = []
    for line in text.split("\n"):
        s = line.strip()
        if not s:
            continue
        if re.fullmatch(r"\d{1,3}", s):       # lone page numbers
            continue
        lines.append(s)
    return "\n".join(lines)

def parse_pdf(path: Path):
    doc = fitz.open(path)
    pages = []
    for i, page in enumerate(doc, start=1):
        raw = page.get_text("text", sort=True)
        pages.append({"page": i, "text": clean_page_text(raw)})

    # find the LAST references heading and cut everything after it
    cut_page, cut_line = None, None
    for p in pages:
        for j, line in enumerate(p["text"].split("\n")):
            if REF_HEADING.match(line):
                cut_page, cut_line = p["page"], j
    if cut_page is not None:
        kept = []
        for p in pages:
            if p["page"] < cut_page:
                kept.append(p)
            elif p["page"] == cut_page:
                before = "\n".join(p["text"].split("\n")[:cut_line])
                kept.append({"page": p["page"], "text": before})
        pages = kept
    return pages

if __name__ == "__main__":
    meta = json.load(open("data/metadata.json", encoding="utf-8"))
    for pdf in sorted(PDF_DIR.glob("*.pdf")):
        pid = pdf.stem
        if pid not in meta:
            continue
        pages = parse_pdf(pdf)
        out = {**meta[pid], "pages": pages}
        with open(CLEAN_DIR / f"{pid}.json", "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
        words = sum(len(p["text"].split()) for p in pages)
        print(f"{pid}: {len(pages)} pages, {words} words")