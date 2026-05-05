from pathlib import Path

from doculoom.placeholders import extract_placeholders


FIXTURES = Path(__file__).resolve().parents[1] / "templates"


def test_extracts_placeholders_split_across_runs():
    placeholders = extract_placeholders(FIXTURES / "paragraph.docx")

    assert [placeholder.name for placeholder in placeholders] == ["text"]


def test_extracts_multiple_placeholders_from_real_template():
    placeholders = extract_placeholders(FIXTURES / "image.docx")

    assert [placeholder.name for placeholder in placeholders] == [
        "image_description",
        "image_source",
        "image_number",
        "image_title",
    ]


def test_extracts_master_subdoc_placeholders():
    placeholders = extract_placeholders(FIXTURES / "master.docx")

    assert [(placeholder.name, placeholder.kind) for placeholder in placeholders] == [
        ("titul_block", "subdoc"),
        ("body_block", "subdoc"),
        ("conclusion_block", "subdoc"),
    ]
