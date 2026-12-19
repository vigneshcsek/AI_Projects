from collections import Counter
from loaders import load_folder
from chunker import chunk_records

records = load_folder("docs")
chunks = chunk_records(records)

print("\nTotal chunks:", len(chunks))

per_file = Counter(c["source"] for c in chunks)
for name, count in per_file.items():
    print(f"  {name}: {count} chunks")

sizes = [len(c["text"].split()) for c in chunks]
print("Words per chunk -> min:", min(sizes), "max:", max(sizes), "avg:", sum(sizes) // len(sizes))

for c in [chunks[0], chunks[len(chunks) // 2], chunks[-1]]:
    print("-" * 60)
    print(c["chunk_id"])
    print(c["text"][:400])