from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET

import pytest

from doculoom.errors import DocumentMergeError
from doculoom.merger import merge_documents
from doculoom.renderer import render_template


FIXTURES = Path(__file__).resolve().parents[1] / "templates"
OUTPUTS = Path(__file__).resolve().parents[1] / "test_outputs"
W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def docx_text(path: Path) -> str:
    with ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
    return "\n".join(
        "".join(node.text or "" for node in paragraph.iter(W_NS + "t"))
        for paragraph in root.iter(W_NS + "p")
    )


def test_merge_documents_rejects_empty_input():
    with pytest.raises(DocumentMergeError):
        merge_documents([], OUTPUTS / "empty.docx")


def test_merge_documents_appends_rendered_documents_in_order():
    first = render_template(
        FIXTURES / "paragraph.docx",
        {"text": "First block"},
        OUTPUTS / "merge-first.docx",
    )
    second = render_template(
        FIXTURES / "conclusion.docx",
        {"conclusion_text": "Second block"},
        OUTPUTS / "merge-second.docx",
    )

    output_path = merge_documents([first, second], OUTPUTS / "merged.docx")

    text = docx_text(output_path)
    assert text.index("First block") < text.index("Second block")
