"""Simple document ingestion and parsing utilities.

Supports plain text, Markdown (treated as text), HTML, PDF, and DOCX.
Returns extracted text and simple metadata (title, content_type).
"""
from typing import Tuple, Dict
import io
import os
from bs4 import BeautifulSoup

try:
    import pdfplumber
except Exception:
    pdfplumber = None  # optional

try:
    import docx
except Exception:
    docx = None  # optional


def parse_text(content: bytes) -> str:
    return content.decode('utf-8', errors='ignore')


def parse_html(content: bytes) -> str:
    s = content.decode('utf-8', errors='ignore')
    soup = BeautifulSoup(s, 'html.parser')
    # remove script/style
    for tag in soup(['script', 'style']):
        tag.decompose()
    text = soup.get_text(separator='\n')
    return '\n'.join([line.strip() for line in text.splitlines() if line.strip()])


def parse_pdf(content: bytes) -> str:
    if pdfplumber is None:
        raise RuntimeError('pdfplumber not installed')
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        pages = [p.extract_text() or '' for p in pdf.pages]
    return '\n\n'.join(pages)


def parse_docx(content: bytes) -> str:
    if docx is None:
        raise RuntimeError('python-docx not installed')
    bio = io.BytesIO(content)
    d = docx.Document(bio)
    paragraphs = [p.text for p in d.paragraphs]
    return '\n'.join([p for p in paragraphs if p])


def parse_file(content: bytes, filename: str) -> Tuple[str, Dict]:
    _, ext = os.path.splitext(filename.lower())
    meta = {'filename': filename}
    if ext in ('.txt', '.md'):
        return parse_text(content), meta
    if ext in ('.html', '.htm'):
        return parse_html(content), meta
    if ext == '.pdf':
        text = parse_pdf(content)
        return text, meta
    if ext in ('.docx', '.doc'):
        text = parse_docx(content)
        return text, meta
    # fallback: try HTML, then text
    try:
        return parse_html(content), meta
    except Exception:
        return parse_text(content), meta
