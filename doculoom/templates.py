from pathlib import Path

from doculoom.models import TemplateBlock


def list_template_blocks(template_dir: Path) -> list[TemplateBlock]:
    root = Path(template_dir)
    template_name = root.name
    blocks = []

    for path in sorted(root.glob("*.docx")):
        blocks.append(
            TemplateBlock(
                template_name=template_name,
                block_name=path.stem,
                path=path,
                is_master=path.stem == "master",
            )
        )

    return blocks
