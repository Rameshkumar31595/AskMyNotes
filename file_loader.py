import os
from chunker import load_chunks

CHUNK_SIZE = 600  # characters per chunk for PDF and PPT


def split_text(text, size=CHUNK_SIZE):
    # cut long text into pieces, at word boundaries
    words = text.split()
    pieces, current = [], ""
    for w in words:
        if current and len(current) + len(w) + 1 > size:
            pieces.append(current)
            current = w
        else:
            current = (current + " " + w).strip()
    if current:
        pieces.append(current)
    return pieces


def load_pdf(path):
    from pypdf import PdfReader
    name = os.path.basename(path)
    chunks = []
    for number, page in enumerate(PdfReader(path).pages, start=1):
        text = page.extract_text() or ""
        for piece in split_text(" ".join(text.split())):
            chunks.append({"title": name + ", page " + str(number), "text": piece})
    return chunks


def load_pptx(path):
    from pptx import Presentation
    name = os.path.basename(path)
    chunks = []
    for number, slide in enumerate(Presentation(path).slides, start=1):
        parts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                parts.append(shape.text_frame.text)
        text = " ".join(" ".join(parts).split())
        for piece in split_text(text):
            chunks.append({"title": name + ", slide " + str(number), "text": piece})
    return chunks


def load_any(path):
    if not os.path.isfile(path):
        raise ValueError("File not found: " + path + ". Check the name and the folder.")
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        chunks = load_pdf(path)
    elif ext == ".pptx":
        chunks = load_pptx(path)
    elif ext == ".txt":
        chunks = load_chunks(path)
    else:
        raise ValueError("Unsupported file type " + ext + ". Use .txt, .pdf or .pptx.")
    if not chunks:
        raise ValueError("No readable text found in " + os.path.basename(path)
                         + ". Scanned PDFs and image-only slides are not supported.")
    return chunks
