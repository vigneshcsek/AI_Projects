import ollama
from pymilvus import MilvusClient

EMBED_MODEL = "nomic-embed-text"
LLM_MODEL = "llama3.2:3b"
COLLECTION = "multidoc_rag"
TOP_K = 5

client = MilvusClient(uri="http://localhost:19530")


def retrieve(question):
    resp = ollama.embed(model=EMBED_MODEL, input="search_query: " + question)
    query_vector = resp["embeddings"][0]
    results = client.search(
        collection_name=COLLECTION,
        data=[query_vector],
        limit=TOP_K,
        output_fields=["source", "page", "text"],
    )
    return results[0]


def build_prompt(question, hits):
    parts = []
    for n, hit in enumerate(hits, start=1):
        e = hit["entity"]
        label = e["source"]
        if e["page"] != -1:
            label += f", page {e['page']}"
        parts.append(f"[{n}] ({label})\n{e['text']}")
    context = "\n\n".join(parts)

    return f"""You are a careful assistant. Answer the question using ONLY the context below.
If the answer is not in the context, reply exactly: I could not find this in the documents.
Mention the source numbers you used.

Context:
{context}

Question: {question}
Answer:"""


while True:
    question = input("\nAsk a question (or type exit): ").strip()
    if question.lower() in ("exit", "quit", ""):
        break

    hits = retrieve(question)

    print("\nRetrieved chunks:")
    for n, hit in enumerate(hits, start=1):
        e = hit["entity"]
        print(f"  [{n}] score={hit['distance']:.3f} | {e['source']} | page {e['page']}")

    prompt = build_prompt(question, hits)
    response = ollama.chat(
        model=LLM_MODEL,
        messages=[{"role": "user", "content": prompt}],
        options={"temperature": 0},
    )
    print("\nAnswer:\n", response["message"]["content"])