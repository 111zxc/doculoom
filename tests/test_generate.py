import json
from pathlib import Path

from doculoom.generate import generate_document
from doculoom.manifest import create_manifest_draft, save_manifest


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "templates"
OUTPUTS = ROOT / "test_outputs" / "generate"


def configured_manifest():
    manifest = create_manifest_draft(FIXTURES)
    manifest["master"]["slots"]["titul_block"]["accepts"] = ["titul"]
    manifest["master"]["slots"]["conclusion_block"]["accepts"] = ["conclusion"]
    manifest["blocks"]["image"]["fields"]["image_source"]["type"] = "image"
    return manifest


def valid_request():
    return {
        "document_type": "templates",
        "blocks": [
            {
                "type": "titul",
                "slot": "titul_block",
                "data": {
                    "faculty_title": "Институт",
                    "kafedra_title": "Кафедра",
                    "pr_number": "1",
                    "discipline_title": "Дисциплина",
                    "group": "ИКБО-01-25",
                    "student_fullname": "Иванов И.И.",
                    "teacher_fullname": "Петров П.П.",
                    "day": "5",
                    "month": "мая",
                    "year": "2026",
                },
            },
            {"type": "paragraph", "slot": "body_block", "data": {"text": "Body"}},
            {
                "type": "conclusion",
                "slot": "conclusion_block",
                "data": {"conclusion_text": "Done"},
            },
        ],
    }


def test_generate_document_returns_validation_issues_without_raising():
    manifest_path = OUTPUTS / "doculoom.yaml"
    save_manifest(configured_manifest(), manifest_path)
    request = valid_request()
    request["blocks"][1]["slot"] = "missing_slot"

    result = generate_document(manifest_path, request, OUTPUTS / "invalid.docx")

    assert not result.ok
    assert result.output_path is None
    assert result.issues[0].code == "unknown_slot"


def test_generate_document_builds_valid_request_from_dict():
    manifest_path = OUTPUTS / "doculoom.yaml"
    output_path = OUTPUTS / "generated.docx"
    save_manifest(configured_manifest(), manifest_path)

    result = generate_document(manifest_path, valid_request(), output_path)

    assert result.ok
    assert result.output_path == output_path
    assert output_path.exists()


def test_generate_document_accepts_request_json_path():
    manifest_path = OUTPUTS / "doculoom.yaml"
    request_path = OUTPUTS / "request.json"
    output_path = OUTPUTS / "generated-from-path.docx"
    save_manifest(configured_manifest(), manifest_path)
    request_path.write_text(json.dumps(valid_request(), ensure_ascii=False), encoding="utf-8")

    result = generate_document(manifest_path, request_path, output_path)

    assert result.ok
    assert result.output_path == output_path
