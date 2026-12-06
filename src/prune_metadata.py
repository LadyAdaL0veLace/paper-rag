import json

REMOVE = [
    "2402.11788v1", "2201.08385v2", "2203.04961v2", "1612.07180v2",
    "2403.10885v1", "2310.15094v1", "2407.00967v1", "2603.15814v2",
    "2010.03244v1", "2604.12693v1",
]

with open("data/metadata.json", encoding="utf-8") as f:
    meta = json.load(f)

for pid in REMOVE:
    meta.pop(pid, None)

with open("data/metadata.json", "w", encoding="utf-8") as f:
    json.dump(meta, f, indent=2, ensure_ascii=False)

print(f"{len(meta)} papers remaining.")