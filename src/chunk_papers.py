import json
import re
from collections import Counter
from pathlib import Path

import pymupdf

PDF_DIR = Path("data/pdfs")
META_PATH = Path("data/metadata.json")

CHUNK_WORDS = 300     # target chunk size in words
OVERLAP = 50          # words shared between neighbouring chunks
MIN_WORDS = 40        # drop tiny leftover chunks
MIN_HEADINGS = 3      # fewer headings than this -> fall back to fixed-size
MIN_ALPHA = 0.30      # drop chunks where fewer than this share of tokens are normal words

KNOWN = {
    "abstract", "introduction", "related work", "related works", "background",
    "literature review", "materials and methods", "methods", "methodology",
    "proposed method", "proposed methods", "proposed approach", "experiments",
    "experiment", "experimental setup", "experiments and results",
    "experimental results", "results", "results and discussion", "discussion",
    "conclusion", "conclusions", "conclusion and future work", "limitations",
    "summary and conclusions", "references", "bibliography",
    "acknowledgements", "acknowledgments", "acknowledgement",
}
KNOWN_MAP = {k.replace(" ", ""): k for k in KNOWN}   # lets "I NTRODUCTION" match
REF_KEYS = {"references", "bibliography"}
ACK_KEYS = {"acknowledgements", "acknowledgments", "acknowledgement"}
EXEMPT_UNNUMBERED = {"abstract", "appendix"} | REF_KEYS | ACK_KEYS
STOP_NAMES = {"epochs", "epoch", "accuracy", "loss", "precision", "recall",
              "iterations", "f score"}
TRAILING = {"and", "of", "the", "for", "in", "on", "with", "to", "a", "an", "via", "or"}

SUBSECTION = re.compile(r"^\s*\d+\.\d+")
TOP_NUM = re.compile(r"^\s*(?:(\d{1,2})(?:\.\s*|\s+)|([IVX]{1,5})\.\s*)(\S.*)$")
CAPTION = re.compile(r"^\s*(fig\.?|figure|table)\b", re.I)
APPENDIX = re.compile(r"^\s*(appendix|supplementary (material|information))\b", re.I)
ARXIV = re.compile(r"^arxiv:\d{4}\.\d{4,5}", re.I)


def norm(s):
    return re.sub(r"[^a-z ]", "", s.lower()).strip()


def label_for(name, canon):
    if canon:
        return canon.capitalize()
    name = name.strip()
    return name.title() if name.isupper() else name


def extract_lines(pdf_path):
    """Return every text line with its page, font size and boldness."""
    doc = pymupdf.open(pdf_path)
    lines = []
    for pno, page in enumerate(doc, start=1):
        height = page.rect.height
        for block in page.get_text("dict")["blocks"]:
            if block.get("type") != 0:      # skip images
                continue
            for line in block["lines"]:
                real = [s for s in line["spans"] if s["text"].strip()]
                if not real:
                    continue
                y0, y1 = line["bbox"][1], line["bbox"][3]
                if y1 < 0.05 * height or y0 > 0.95 * height:
                    continue                # running headers / footers
                # keep ALL spans (including space-only ones) so words stay separated
                text = re.sub(r"\s+", " ", "".join(s["text"] for s in line["spans"])).strip()
                if re.fullmatch(r"\d{1,3}", text) or ARXIV.match(text):
                    continue                # page numbers, arXiv side stamp
                main = max(real, key=lambda s: len(s["text"]))
                lines.append({
                    "page": pno,
                    "text": text,
                    "size": round(main["size"], 1),
                    "bold": bool(main["flags"] & 16) or "bold" in main["font"].lower(),
                })
    doc.close()
    return lines


def body_size(lines):
    counts = Counter()
    for l in lines:
        counts[l["size"]] += len(l["text"])
    return counts.most_common(1)[0][0] if counts else 10.0


def detect_heading(text, size, bold, body):
    """Return (label, number, numbered, strong, known) or None."""
    text = text.strip()
    if not text or len(text) > 80 or len(text.split()) > 10:
        return None
    if not re.search(r"[A-Za-z]", text) or CAPTION.match(text):
        return None
    strong = bold or size >= body + 0.8
    if APPENDIX.match(text):
        return ("Appendix", None, False, True, True) if (strong or text.isupper()) else None
    if SUBSECTION.match(text):              # 4.1, 4.1.2 ... stay inside the section
        return None
    m = TOP_NUM.match(text)
    if m:
        num = int(m.group(1)) if m.group(1) else None
        name, numbered = m.group(3).strip(), True
    else:
        num, name, numbered = None, text, False
    if re.search(r"[:;,]", name) or name.endswith("."):
        return None
    canon = KNOWN_MAP.get(norm(name).replace(" ", ""))
    if canon:
        if numbered or strong or text.isupper():
            return (label_for(name, canon), num, numbered, strong, True)
        return None
    words = name.split()
    if not numbered or not name[:1].isupper() or len(words) > 8:
        return None
    if re.search(r"\d", name) or words[-1].lower() in TRAILING or norm(name) in STOP_NAMES:
        return None
    return (label_for(name, None), num, True, strong, False)


def find_headings(lines, body):
    """Two passes: accept plausible headings, then drop likely sub-headings."""
    cands, last_num, seen_main = [], 0, False
    for l in lines:
        c = detect_heading(l["text"], l["size"], l["bold"], body)
        label, is_numbered = None, False
        if c:
            name, num, numbered, strong, known = c
            if known:
                ok = True
            elif not seen_main:             # unknown headings only after Introduction etc.
                ok = False
            elif num is not None:           # arabic number: must follow the sequence
                ok = 1 <= num <= 15 and num <= last_num + 2 and (strong or num == last_num + 1)
            else:                           # roman numeral
                ok = strong
            if ok:
                label, is_numbered = name, numbered
                if known and norm(name) not in EXEMPT_UNNUMBERED:
                    seen_main = True
                if num is not None and num > last_num:
                    last_num = num
        cands.append((l, label, is_numbered))

    n_numbered = sum(1 for _, lab, numd in cands if lab and numd)
    out = []
    for l, lab, numd in cands:
        # numbered paper: lone words like "Discussion" are sub-headings, not sections
        if lab and not numd and n_numbered >= 3 and norm(lab) not in EXEMPT_UNNUMBERED:
            lab = None
        out.append((l, lab))
    return out


def add_line(words, text, page):
    """Append a line's words, re-joining words hyphenated across lines."""
    toks = text.split()
    if not toks:
        return
    if words and words[-1][0].endswith("-") and len(words[-1][0]) > 1 and toks[0][:1].islower():
        prev, pg = words.pop()
        words.append((prev[:-1] + toks[0], pg))
        toks = toks[1:]
    words.extend((t, page) for t in toks)


def build_sections(lines):
    body = body_size(lines)
    tagged = find_headings(lines, body)

    sections = [["Front matter", []]]
    all_words = []
    n_headings = 0
    skip = None                              # None, "refs" or "ack"
    for l, h in tagged:
        is_heading = False
        if h:
            key = norm(h)
            if key in REF_KEYS:
                skip = "refs"
            elif key == "appendix":
                skip, is_heading = None, True
            elif skip == "refs":
                pass                         # headings inside the reference list are noise
            elif key in ACK_KEYS:
                skip = "ack"
            else:
                skip, is_heading = None, True
        if skip:
            continue
        add_line(all_words, l["text"], l["page"])
        if is_heading:
            n_headings += 1
            if norm(h) != norm(sections[-1][0]):   # repeated label -> same section
                sections.append([h, []])
        else:
            add_line(sections[-1][1], l["text"], l["page"])
    return sections, n_headings, all_words


def chunk_words(words):
    pieces, step, i = [], CHUNK_WORDS - OVERLAP, 0
    while i < len(words):
        piece = words[i : i + CHUNK_WORDS]
        if len(piece) >= MIN_WORDS or (not pieces and len(piece) >= 20):
            pieces.append(piece)
        if i + CHUNK_WORDS >= len(words):
            break
        i += step
    return pieces


def make_record(info, n, section, piece):
    return {
        "chunk_id": f"{info['id']}_{n:03d}",
        "paper_id": info["id"],
        "title": info["title"],
        "year": info["year"],
        "url": info["url"],
        "section": section,
        "page_start": piece[0][1],
        "page_end": piece[-1][1],
        "n_words": len(piece),
        "text": " ".join(w for w, _ in piece),
    }


def looks_glued(chunk):
    return any(len(t) > 30 and not re.search(r"[/_\-.@=:]", t) for t in chunk["text"].split())

def alpha_ratio(text):
    """Share of tokens that look like ordinary words (figure/table soup scores low)."""
    toks = text.split()
    if not toks:
        return 0.0
    good = sum(1 for t in toks if re.fullmatch(r"\(?[A-Za-z]{3,}[.,;:)\]]*", t))
    return good / len(toks)

def main():
    meta = json.load(open(META_PATH, encoding="utf-8"))
    section_chunks, fixed_chunks = [], []

    for pid, info in meta.items():
        pdf = PDF_DIR / f"{pid}.pdf"
        if not pdf.exists():
            print(f"{pid}: PDF missing, skipped")
            continue

        lines = extract_lines(pdf)
        raw = sum(len(l["text"].split()) for l in lines)
        sections, n_head, all_words = build_sections(lines)
        use_sections = n_head >= MIN_HEADINGS

        n = 0
        if use_sections:
            for name, words in sections:
                for piece in chunk_words(words):
                    section_chunks.append(make_record(info, n, name, piece))
                    n += 1
        else:
            for piece in chunk_words(all_words):
                section_chunks.append(make_record(info, n, "Unknown section", piece))
                n += 1

        for k, piece in enumerate(chunk_words(all_words)):
            fixed_chunks.append(make_record(info, k, "N/A", piece))

        mode = "SECTIONS" if use_sections else "FALLBACK"
        names = [s[0] for s in sections if s[1]]
        print(f"\n{pid}: {n_head} headings -> {mode}, {n} chunks, kept {len(all_words)} of {raw} words")
        print("   ", " | ".join(names)[:220])

    # drop chunks that are mostly figure/table/equation noise
    for label, chunks in (("section", section_chunks), ("fixed", fixed_chunks)):
        dropped = [c for c in chunks if alpha_ratio(c["text"]) < MIN_ALPHA]
        print(f"\nDropped {len(dropped)} noisy {label} chunks:")
        for c in dropped:
            print(f'   {c["chunk_id"]} p{c["page_start"]} ratio {alpha_ratio(c["text"]):.2f}: {c["text"][:70]}')
    section_chunks = [c for c in section_chunks if alpha_ratio(c["text"]) >= MIN_ALPHA]
    fixed_chunks = [c for c in fixed_chunks if alpha_ratio(c["text"]) >= MIN_ALPHA]

    for c in section_chunks:
        if looks_glued(c):
            odd = [t for t in c["text"].split() if len(t) > 30 and not re.search(r"[/_\-.@=:]", t)]
            print("GLUE CHECK", c["chunk_id"], odd[:3])

    with open("data/chunks_section.json", "w", encoding="utf-8") as f:
        json.dump(section_chunks, f, ensure_ascii=False, indent=1)
    with open("data/chunks_fixed.json", "w", encoding="utf-8") as f:
        json.dump(fixed_chunks, f, ensure_ascii=False, indent=1)

    print(f"\nSection-aware chunks: {len(section_chunks)}")
    print(f"Fixed-size chunks:    {len(fixed_chunks)}")


if __name__ == "__main__":
    main()