from pathlib import Path

from doculoom.templates import list_template_blocks


FIXTURES = Path(__file__).resolve().parents[1] / "templates"


def test_lists_docx_blocks_and_marks_master_template():
    blocks = list_template_blocks(FIXTURES)

    assert [(block.block_name, block.is_master) for block in blocks] == [
        ("conclusion", False),
        ("image", False),
        ("master", True),
        ("paragraph", False),
        ("titul", False),
    ]
