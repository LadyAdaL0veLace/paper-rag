import json
import random
import sys
from collections import Counter

strategy = sys.argv[1] if len(sys.argv) > 1 else "section"
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
chunks = json.load(open(f"data/chunks_{strategy}.json", encoding="utf-8"))

print("Most common section labels:")
for name, count in Counter(c["section"] for c in chunks).most_common(10):
    print(f"  {count:4d}  {name}")

random.seed(seed)
for c in random.sample(chunks, 4):
    print("\n" + "=" * 80)
    print(c["title"])
    print(f'Section: {c["section"]} | pages {c["page_start"]}-{c["page_end"]} | {c["n_words"]} words')
    print(c["text"][:700])