from pathlib import Path

from doculoom.manifest import create_manifest_draft, load_manifest, save_manifest


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "templates"
OUTPUTS = ROOT / "test_outputs" / "manifest"


def test_create_manifest_draft_from_template_directory():
    manifest = create_manifest_draft(FIXTURES)

    assert manifest["version"] == 1
    assert manifest["document_type"] == "templates"
    assert manifest["master"]["template"] == "master.docx"
    assert manifest["master"]["slots"]["titul_block"]["role"] == "block"
    assert manifest["master"]["slots"]["titul_block"]["accepts"] == []
    assert manifest["master"]["slots"]["titul_block"]["multiple"] is False
    assert manifest["master"]["slots"]["body_block"]["multiple"] is True
    assert manifest["master"]["slots"]["body_block"]["role"] == "body"
    assert manifest["master"]["slots"]["body_block"]["accepts"] == [
        "conclusion",
        "image",
        "paragraph",
        "titul",
    ]
    assert manifest["master"]["slots"]["conclusion_block"]["role"] == "block"
    assert manifest["master"]["slots"]["conclusion_block"]["accepts"] == []
    assert manifest["blocks"]["image"]["fields"]["image_source"]["type"] == "text"
    assert manifest["blocks"]["image"]["fields"]["image_number"]["type"] == "text"
    assert manifest["blocks"]["image"]["fields"]["image_source"]["example"] == ""
    assert "role" not in manifest["blocks"]["paragraph"]
    assert manifest["blocks"]["conclusion"]["layout"]["page_break_before"] is False
    assert manifest["blocks"]["conclusion"]["layout"]["page_break_after"] is False
    assert manifest["blocks"]["titul"]["layout"]["page_break_before"] is False
    assert manifest["blocks"]["titul"]["layout"]["page_break_after"] is False


def test_save_and_load_manifest_yaml():
    output_path = OUTPUTS / "doculoom.yaml"
    manifest = create_manifest_draft(FIXTURES)

    save_manifest(manifest, output_path)
    loaded = load_manifest(output_path)

    assert loaded == manifest
