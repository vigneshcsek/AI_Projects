import ollama
from pymilvus import MilvusClient
from loaders import load_folder
from chunker import chunk_records

EMBED_MODEL = "nomic-embed-text"
COLLECTION = "multidoc_rag"
BATCH_SIZE = 16


def embed_batch(texts):
    prefixed = ["search_document: " + t for t in texts]
    resp = ollama.embed(model=EMBED_MODEL, input=prefixed)
    return resp["embeddings"]


records = load_folder("docs")
chunks = chunk_records(records)
print(f"Chunks to embed: {len(chunks)}")

vectors = []
for start in range(0, len(chunks), BATCH_SIZE):
    batch = chunks[start:start + BATCH_SIZE]
    vectors.extend(embed_batch([c["text"] for c in batch]))
    print(f"Embedded {min(start + BATCH_SIZE, len(chunks))}/{len(chunks)}")

dim = len(vectors[0])
print("Vector dimension:", dim)

client = MilvusClient(uri="http://localhost:19530")
if client.has_collection(COLLECTION):
    client.drop_collection(COLLECTION)
client.create_collection(
    collection_name=COLLECTION,
    dimension=dim,
    metric_type="COSINE",
)

rows = []
for i, (chunk, vector) in enumerate(zip(chunks, vectors)):
    rows.append({
        "id": i,
        "vector": vector,
        "chunk_id": chunk["chunk_id"],
        "source": chunk["source"],
        "page": chunk["page"] if chunk["page"] is not None else -1,
        "text": chunk["text"],
    })

client.insert(collection_name=COLLECTION, data=rows)
print("Stored rows:", client.get_collection_stats(COLLECTION))