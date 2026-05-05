from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET

import pytest

from doculoom.errors import MissingPlaceholderValueError
from doculoom.assembler import assemble_document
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


def test_assembles_rendered_blocks_into_master_template():
    titul = render_template(
        FIXTURES / "titul.docx",
        {
            "faculty_title": "Институт тестирования",
            "kafedra_title": "Кафедра документов",
            "pr_number": "1",
            "discipline_title": "Автоматизация документов",
            "group": "ИКБО-01-25",
            "student_fullname": "Иванов И.И.",
            "teacher_fullname": "Петров П.П.",
            "day": "5",
            "month": "мая",
            "year": "2026",
        },
        OUTPUTS / "titul.rendered.docx",
    )
    body = render_template(
        FIXTURES / "paragraph.docx",
        {"text": "Основной текст отчета"},
        OUTPUTS / "body.rendered.docx",
    )
    conclusion = render_template(
        FIXTURES / "conclusion.docx",
        {"conclusion_text": "Итоговый вывод"},
        OUTPUTS / "conclusion.rendered.docx",
    )

    output_path = assemble_document(
        FIXTURES / "master.docx",
        {
            "titul_block": titul,
            "body_block": body,
            "conclusion_block": conclusion,
        },
        OUTPUTS / "report.docx",
    )

    text = docx_text(output_path)
    assert "Иванов И.И." in text
    assert "Основной текст отчета" in text
    assert "Итоговый вывод" in text
    assert "{{p titul_block }}" not in text


def test_assembly_fails_when_master_subdoc_block_is_missing():
    with pytest.raises(MissingPlaceholderValueError) as error:
        assemble_document(
            FIXTURES / "master.docx",
            {},
            OUTPUTS / "missing-blocks.docx",
        )

    assert error.value.missing == ["titul_block", "body_block", "conclusion_block"]
