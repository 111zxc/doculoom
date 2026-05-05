from pathlib import Path

from doculoom.manifest import create_manifest_draft
from doculoom.validation import (
    generate_request_schema,
    validate_build_request,
    validate_manifest,
)


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "templates"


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
                "type": "image",
                "slot": "body_block",
                "data": {
                    "image_description": "Image",
                    "image_source": {"type": "image", "path": "tests/fixtures/456.jpg", "width_mm": 120},
                    "image_number": "1",
                    "image_title": "Title",
                },
            },
            {
                "type": "conclusion",
                "slot": "conclusion_block",
                "data": {"conclusion_text": "Done"},
            },
        ],
    }


def test_validate_manifest_reports_unknown_accepted_block():
    manifest = configured_manifest()
    manifest["master"]["slots"]["titul_block"]["accepts"] = ["missing"]

    result = validate_manifest(manifest, Path.cwd())

    assert not result.ok
    assert result.issues[0].code == "unknown_accepted_block"
    assert result.issues[0].path == "master.slots.titul_block.accepts[0]"


def test_validate_build_request_reports_missing_field_without_stacktrace():
    manifest = configured_manifest()
    request = valid_request()
    del request["blocks"][0]["data"]["student_fullname"]

    result = validate_build_request(manifest, request, Path.cwd())

    assert not result.ok
    assert any(issue.code == "missing_field" for issue in result.issues)


def test_validate_build_request_reports_image_path_errors():
    manifest = configured_manifest()
    request = valid_request()
    request["blocks"][2]["data"]["image_source"]["path"] = "images/missing.jpg"

    result = validate_build_request(manifest, request, Path.cwd())

    assert not result.ok
    assert any(issue.code == "image_not_found" for issue in result.issues)


def test_generate_request_schema_uses_manifest_field_types():
    manifest = configured_manifest()

    schema = generate_request_schema(manifest)

    assert schema["type"] == "object"
    block_variants = schema["properties"]["blocks"]["items"]["oneOf"]
    image_variant = next(
        variant for variant in block_variants if variant["properties"]["type"]["const"] == "image"
    )
    image_source_schema = image_variant["properties"]["data"]["properties"]["image_source"]
    assert image_source_schema["type"] == "object"
    assert image_source_schema["properties"]["type"]["const"] == "image"
