from pathlib import Path
from pypdf import PdfReader
from docx import Document
from bs4 import BeautifulSoup


def load_pdf(path):
    records = []
    reader = PdfReader(path)
    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            records.append({"source": path.name, "page": page_number, "text": text})
    return records


def load_docx(path):
    doc = Document(path)
    parts = []

    for para in doc.paragraphs:
        if para.text.strip():
            parts.append(para.text.strip())

    for table in doc.tables:
        headers = [cell.text.strip() for cell in table.rows[0].cells]
        for row in table.rows[1:]:
            values = [cell.text.strip() for cell in row.cells]
            pairs = [f"{h}: {v}" for h, v in zip(headers, values)]
            parts.append(", ".join(pairs))

    text = "\n\n".join(parts)
    return [{"source": path.name, "page": None, "text": text}]


def load_html(path):
    html = path.read_text(encoding="utf-8", errors="ignore")
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()

    parts = []
    for element in soup.find_all(["h1", "h2", "h3", "h4", "p", "li", "tr"]):
        if element.name == "tr":
            cells = [c.get_text(" ", strip=True) for c in element.find_all(["th", "td"])]
            text = " | ".join(cells)
        else:
            text = element.get_text(" ", strip=True)
        if text:
            parts.append(text)

    text = "\n\n".join(parts)
    return [{"source": path.name, "page": None, "text": text}]


def load_txt(path):
    text = path.read_text(encoding="utf-8", errors="ignore")
    return [{"source": path.name, "page": None, "text": text}]


LOADERS = {
    ".pdf": load_pdf,
    ".docx": load_docx,
    ".html": load_html,
    ".htm": load_html,
    ".txt": load_txt,
}


def load_folder(folder):
    all_records = []
    for path in sorted(Path(folder).iterdir()):
        loader = LOADERS.get(path.suffix.lower())
        if loader is None:
            print(f"Skipping unsupported file: {path.name}")
            continue
        records = loader(path)
        print(f"Loaded {path.name}: {len(records)} record(s)")
        all_records.extend(records)
    return all_records