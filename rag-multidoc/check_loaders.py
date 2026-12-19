from loaders import load_folder

records = load_folder("docs")

print("\nTotal records:", len(records))
for r in records:
    print("-" * 60)
    print("Source:", r["source"], "| Page:", r["page"], "| Characters:", len(r["text"]))
    print(r["text"][:300])