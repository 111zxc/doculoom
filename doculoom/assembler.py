from pathlib import Path

from doculoom.errors import DocumentAssemblyError, MissingPlaceholderValueError, TemplateNotFoundError
from doculoom.placeholders import extract_placeholders


def assemble_document(
    master_template_path: Path,
    blocks: dict[str, Path],
    output_path: Path,
) -> Path:
    master_path = Path(master_template_path)
    if not master_path.exists():
        raise TemplateNotFoundError(master_path)

    subdoc_placeholders = [
        placeholder.name
        for placeholder in extract_placeholders(master_path)
        if placeholder.kind == "subdoc"
    ]
    missing = [name for name in subdoc_placeholders if name not in blocks]
    if missing:
        raise MissingPlaceholderValueError(master_path, missing)

    for name, block_path in blocks.items():
        if not Path(block_path).exists():
            raise DocumentAssemblyError(f"Block for {name!r} does not exist: {block_path}")

    from docxtpl import DocxTemplate

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    template = DocxTemplate(master_path)
    context = {
        name: template.new_subdoc(str(blocks[name]))
        for name in subdoc_placeholders
    }
    template.render(context)
    template.save(output)
    return output
