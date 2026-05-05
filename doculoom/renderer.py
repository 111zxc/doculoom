from pathlib import Path

from doculoom.errors import MissingPlaceholderValueError, TemplateNotFoundError
from doculoom.models import DocxImage
from doculoom.placeholders import extract_placeholders


def render_template(
    template_path: Path,
    data: dict[str, object],
    output_path: Path,
) -> Path:
    path = Path(template_path)
    if not path.exists():
        raise TemplateNotFoundError(path)

    required = [
        placeholder.name
        for placeholder in extract_placeholders(path)
        if placeholder.kind == "variable"
    ]
    missing = [name for name in required if _lookup_value(data, name) is None]
    if missing:
        raise MissingPlaceholderValueError(path, missing)

    from docxtpl import DocxTemplate

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    template = DocxTemplate(path)
    template.render(_prepare_context(template, data))
    template.save(output)
    return output


def _lookup_value(data: dict[str, object], name: str) -> object | None:
    current: object = data
    for part in name.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def _prepare_context(template: object, data: dict[str, object]) -> dict[str, object]:
    return {key: _prepare_value(template, value) for key, value in data.items()}


def _prepare_value(template: object, value: object) -> object:
    if isinstance(value, DocxImage):
        from docx.shared import Mm
        from docxtpl import InlineImage

        width = Mm(value.width_mm) if value.width_mm is not None else None
        height = Mm(value.height_mm) if value.height_mm is not None else None
        return InlineImage(template, str(value.path), width=width, height=height)
    if isinstance(value, dict):
        return {key: _prepare_value(template, nested) for key, nested in value.items()}
    if isinstance(value, list):
        return [_prepare_value(template, item) for item in value]
    return value
