import pymupdf

PIDS = ["2505.07654v1", "2406.00532v2", "2610.37026v1"]  # two LOSS papers + one healthy one


def long_tokens(text):
    return sum(1 for t in text.split() if len(t) > 25)


print(f"{'paper':14} {'plain':>6} {'glued':>6} {'spaced':>6} {'filtered':>8} | long tokens: plain glued spaced")
for pid in PIDS:
    doc = pymupdf.open(f"data/pdfs/{pid}.pdf")
    plain = glued = spaced = filtered = 0
    pl = gl = sl = 0
    sample = ""
    for page in doc:
        h = page.rect.height
        t = page.get_text("text")
        plain += len(t.split())
        pl += long_tokens(t)
        for b in page.get_text("dict")["blocks"]:
            if b.get("type") != 0:
                continue
            for ln in b["lines"]:
                parts = [s["text"] for s in ln["spans"]]
                a, c = "".join(parts), " ".join(parts)
                glued += len(a.split())
                spaced += len(c.split())
                gl += long_tokens(a)
                sl += long_tokens(c)
                y0, y1 = ln["bbox"][1], ln["bbox"][3]
                if not (y1 < 0.05 * h or y0 > 0.95 * h):
                    filtered += len(a.split())
                if not sample and long_tokens(a):
                    sample = a[:150]
    print(f"{pid:14} {plain:6d} {glued:6d} {spaced:6d} {filtered:8d} | {pl:>12} {gl:>5} {sl:>6}")
    if sample:
        print("   glued sample:", sample)