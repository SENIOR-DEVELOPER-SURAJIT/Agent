from agent_starter_pack.ingest import parse_file
import io
from docx import Document


def test_parse_text():
    text = b"Hello world" 
    out, meta = parse_file(text, 'test.txt')
    assert 'Hello' in out


def test_parse_docx(tmp_path):
    doc = Document()
    doc.add_paragraph('This is a docx test')
    p = tmp_path / 't.docx'
    doc.save(str(p))
    content = p.read_bytes()
    out, meta = parse_file(content, 't.docx')
    assert 'docx' in out