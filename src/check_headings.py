import json
import re
from pathlib import Path

HEADING = re.compile(
    r"^\s*(?:\d+(?:\.\d+)*\.?|[IVX]+\.?)?\s*"
    r"(abstract|introduction|related work|background|materials and methods|"
    r"methods|methodology|proposed method|experiments?|experimental setup|"
    r"results|results and discussion|discussion|conclusions?|limitations)\s*$",
    re.I,
)

for path in sorted(Path("data/clean").glob("*.json")):
    doc = json.load(open(path, encoding="utf-8"))
    found = []
    for p in doc["pages"]:
        for line in p["text"].split("\n"):
            if HEADING.match(line):
                found.append(f'p{p["page"]}: {line.strip()}')
    status = f"{len(found)} headings" if found else "NO HEADINGS"
    print(f'\n{doc["id"]} ({status})')
    for h in found:
        print("   ", h)