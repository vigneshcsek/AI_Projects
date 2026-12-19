import re

MAX_WORDS = 300
OVERLAP = 50
MIN_WORDS = 15


def split_long(words):
    pieces = []
    step = MAX_WORDS - OVERLAP
    for start in range(0, len(words), step):
        piece = words[start:start + MAX_WORDS]
        pieces.append(" ".join(piece))
        if start + MAX_WORDS >= len(words):
            break
    return pieces


def chunk_text(text):
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]

    chunks = []
    current = []
    current_count = 0

    for para in paragraphs:
        words = para.split()
        count = len(words)

        if count > MAX_WORDS:
            if current:
                chunks.append(" ".join(current))
                current = []
                current_count = 0
            chunks.extend(split_long(words))
            continue

        if current_count + count > MAX_WORDS:
            chunks.append(" ".join(current))
            current = []
            current_count = 0

        current.append(" ".join(words))
        current_count += count

    if current:
        chunks.append(" ".join(current))

    return [c for c in chunks if len(c.split()) >= MIN_WORDS]


def chunk_records(records):
    all_chunks = []
    for rec in records:
        page_label = rec["page"] if rec["page"] is not None else "na"
        for i, text in enumerate(chunk_text(rec["text"])):
            all_chunks.append({
                "chunk_id": f"{rec['source']}::p{page_label}::c{i}",
                "source": rec["source"],
                "page": rec["page"],
                "text": text,
            })
    return all_chunks