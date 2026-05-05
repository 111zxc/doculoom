import json
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET

from doculoom.builder import build_document
from doculoom.manifest import create_manifest_draft, save_manifest


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "templates"
OUTPUTS = ROOT / "test_outputs" / "builder"
W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def docx_text(path: Path) -> str:
    with ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
    return "\n".join(
        "".join(node.text or "" for node in paragraph.iter(W_NS + "t"))
        for paragraph in root.iter(W_NS + "p")
    )


def test_build_document_from_json_request_with_repeated_body_blocks():
    manifest_path = OUTPUTS / "doculoom.yaml"
    request_path = OUTPUTS / "request.json"
    output_path = OUTPUTS / "report.docx"
    manifest = create_manifest_draft(FIXTURES)
    manifest["master"]["slots"]["titul_block"]["accepts"] = ["titul"]
    manifest["master"]["slots"]["conclusion_block"]["accepts"] = ["conclusion"]
    manifest["blocks"]["image"]["fields"]["image_source"]["type"] = "image"
    save_manifest(manifest, manifest_path)
    request_path.parent.mkdir(parents=True, exist_ok=True)
    request_path.write_text(
        json.dumps(
            {
                "document_type": "templates",
                "blocks": [
                    {
                        "type": "titul",
                        "slot": "titul_block",
                        "data": {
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
                    },
                    {
                        "type": "paragraph",
                        "slot": "body_block",
                        "data": {"text": "Первый body-блок"},
                    },
                    {
                        "type": "image",
                        "slot": "body_block",
                        "data": {
                            "image_description": "Блок с картинкой",
                            "image_source": {
                                "type": "image",
                                "path": "tests/fixtures/456.jpg",
                                "width_mm": 120,
                            },
                            "image_number": "1",
                            "image_title": "Тестовое изображение",
                        },
                    },
                    {
                        "type": "paragraph",
                        "slot": "body_block",
                        "data": {"text": "Второй body-блок"},
                    },
                    {
                        "type": "conclusion",
                        "slot": "conclusion_block",
                        "data": {"conclusion_text": "Финальный вывод"},
                    },
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    result = build_document(manifest_path, request_path, output_path)

    text = docx_text(result)
    assert "Иванов И.И." in text
    assert text.index("Первый body-блок") < text.index("Тестовое изображение")
    assert text.index("Тестовое изображение") < text.index("Второй body-блок")
    assert "Финальный вывод" in text
    with ZipFile(result) as archive:
        assert any(name.startswith("word/media/") for name in archive.namelist())
