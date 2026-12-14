import json
from pathlib import Path

from chunk_papers import META_PATH, PDF_DIR, build_sections, extract_lines

meta = json.load(open(META_PATH, encoding="utf-8"))
fixed = json.load(open("data/chunks_fixed.json", encoding="utf-8"))

print(f"{'paper':14} {'day1':>6} {'raw':>6} {'after cut':>9} {'fixed chunks':>12}")
for pid in meta:
    pdf = PDF_DIR / f"{pid}.pdf"
    if not pdf.exists():
        continue
    day1_path = Path("data/clean") / f"{pid}.json"
    day1 = 0
    if day1_path.exists():
        d = json.load(open(day1_path, encoding="utf-8"))
        day1 = sum(len(p["text"].split()) for p in d["pages"])
    lines = extract_lines(pdf)
    raw = sum(len(l["text"].split()) for l in lines)
    _, _, words = build_sections(lines)
    n_fixed = sum(1 for c in fixed if c["paper_id"] == pid)
    flag = "  <-- LOSS" if len(words) < 0.6 * day1 else ""
    print(f"{pid:14} {day1:6d} {raw:6d} {len(words):9d} {n_fixed:12d}{flag}")