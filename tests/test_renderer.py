from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET

import pytest

from doculoom.errors import MissingPlaceholderValueError
from doculoom.models import DocxImage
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


def test_renders_simple_docx_template():
    output_path = OUTPUTS / "paragraph.rendered.docx"

    result = render_template(
        FIXTURES / "paragraph.docx",
        {"text": "Rendered body text"},
        output_path,
    )

    assert result == output_path
    assert "Rendered body text" in docx_text(output_path)
    assert "{{ text }}" not in docx_text(output_path)


def test_rendering_fails_when_required_placeholder_is_missing():
    with pytest.raises(MissingPlaceholderValueError) as error:
        render_template(FIXTURES / "paragraph.docx", {}, OUTPUTS / "missing.docx")

    assert error.value.missing == ["text"]


def test_renders_image_placeholder_as_docx_media():
    output_path = OUTPUTS / "image.rendered.docx"

    render_template(
        FIXTURES / "image.docx",
        {
            "image_description": "Image block",
            "image_source": DocxImage(Path("tests") / "fixtures" / "456.jpg", width_mm=120),
            "image_number": "1",
            "image_title": "Screenshot",
        },
        output_path,
    )

    with ZipFile(output_path) as archive:
        names = archive.namelist()
        document_xml = archive.read("word/document.xml").decode("utf-8")

    assert any(name.startswith("word/media/") for name in names)
    assert "Image block" in docx_text(output_path)
    assert "Screenshot" in docx_text(output_path)
    assert "{{ image_source }}" not in document_xml
