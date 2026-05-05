from __future__ import annotations

from pathlib import Path
from typing import Any

from doculoom.manifest import load_manifest
from doculoom.models import ValidationIssue, ValidationResult

SUPPORTED_FIELD_TYPES = {"text", "image"}
SUPPORTED_SLOT_ROLES = {"body", "block"}


def validate_manifest(manifest: dict[str, Any], base_dir: Path | None = None) -> ValidationResult:
    issues: list[ValidationIssue] = []
    warnings: list[ValidationIssue] = []
    base = Path(base_dir) if base_dir is not None else Path.cwd()
    template_dir = _template_dir(manifest, base)

    if manifest.get("version") != 1:
        issues.append(_issue("unsupported_version", "version", "Manifest version must be 1."))
    if not manifest.get("document_type"):
        issues.append(_issue("missing_document_type", "document_type", "Manifest document_type is required."))

    if not template_dir.exists():
        issues.append(_issue("template_dir_not_found", "template_dir", f"Template directory not found: {template_dir}"))

    master = manifest.get("master")
    if not isinstance(master, dict):
        issues.append(_issue("missing_master", "master", "Manifest master section is required."))
        return ValidationResult(issues, warnings)

    master_template = master.get("template")
    if not master_template:
        issues.append(_issue("missing_master_template", "master.template", "Master template is required."))
    elif not (template_dir / master_template).exists():
        issues.append(_issue("master_template_not_found", "master.template", f"Master template not found: {template_dir / master_template}"))

    slots = master.get("slots")
    if not isinstance(slots, dict) or not slots:
        issues.append(_issue("missing_slots", "master.slots", "At least one master slot is required."))
    else:
        for slot_name, slot in slots.items():
            _validate_slot(slot_name, slot, manifest, issues)

    blocks = manifest.get("blocks")
    if not isinstance(blocks, dict) or not blocks:
        issues.append(_issue("missing_blocks", "blocks", "At least one block template is required."))
    else:
        for block_name, block in blocks.items():
            _validate_block(block_name, block, template_dir, issues)

    return ValidationResult(issues, warnings)


def validate_build_request(
    manifest: dict[str, Any],
    request: dict[str, Any],
    base_dir: Path | None = None,
) -> ValidationResult:
    issues: list[ValidationIssue] = []
    warnings: list[ValidationIssue] = []
    base = Path(base_dir) if base_dir is not None else Path.cwd()
    template_dir = _template_dir(manifest, base)

    if request.get("document_type") != manifest.get("document_type"):
        issues.append(
            _issue(
                "document_type_mismatch",
                "document_type",
                f"Request document_type {request.get('document_type')!r} does not match manifest document_type {manifest.get('document_type')!r}.",
            )
        )

    blocks = request.get("blocks")
    if not isinstance(blocks, list):
        issues.append(_issue("missing_blocks", "blocks", "Request blocks must be an ordered list."))
        return ValidationResult(issues, warnings)

    manifest_blocks = manifest.get("blocks", {})
    slots = manifest.get("master", {}).get("slots", {})
    used_slots: dict[str, int] = {}

    for index, block_request in enumerate(blocks):
        path = f"blocks[{index}]"
        if not isinstance(block_request, dict):
            issues.append(_issue("invalid_block", path, "Block entry must be an object."))
            continue

        block_type = block_request.get("type")
        slot_name = block_request.get("slot")
        data = block_request.get("data")

        if not block_type:
            issues.append(_issue("missing_block_type", f"{path}.type", "Block type is required."))
            continue
        if block_type not in manifest_blocks:
            issues.append(_issue("unknown_block_type", f"{path}.type", f"Unknown block type: {block_type}."))
            continue
        if not slot_name:
            issues.append(_issue("missing_slot", f"{path}.slot", "Block slot is required."))
            continue
        if slot_name not in slots:
            issues.append(_issue("unknown_slot", f"{path}.slot", f"Unknown slot: {slot_name}."))
            continue

        slot = slots[slot_name]
        if block_type not in slot.get("accepts", []):
            issues.append(
                _issue(
                    "slot_does_not_accept_block",
                    f"{path}.slot",
                    f"Slot {slot_name!r} does not accept block type {block_type!r}.",
                )
            )

        used_slots[slot_name] = used_slots.get(slot_name, 0) + 1
        if used_slots[slot_name] > 1 and not slot.get("multiple", False):
            issues.append(_issue("slot_not_multiple", f"{path}.slot", f"Slot {slot_name!r} cannot be used more than once."))

        if not isinstance(data, dict):
            issues.append(_issue("invalid_data", f"{path}.data", "Block data must be an object."))
            continue
        _validate_block_data(manifest_blocks[block_type], data, f"{path}.data", template_dir, issues)

    for slot_name, slot in slots.items():
        if slot.get("required", False) and slot_name not in used_slots:
            issues.append(_issue("required_slot_missing", f"master.slots.{slot_name}", f"Required slot {slot_name!r} is missing from request."))

    return ValidationResult(issues, warnings)


def generate_request_schema(manifest: dict[str, Any]) -> dict[str, Any]:
    block_variants = []
    slots = sorted(manifest.get("master", {}).get("slots", {}).keys())
    for block_name, block in manifest.get("blocks", {}).items():
        fields = block.get("fields", {})
        data_properties = {
            field_name: _field_schema(field.get("type", "text"))
            for field_name, field in fields.items()
        }
        block_variants.append(
            {
                "type": "object",
                "additionalProperties": False,
                "required": ["type", "slot", "data"],
                "properties": {
                    "type": {"const": block_name},
                    "slot": {"type": "string", "enum": slots},
                    "data": {
                        "type": "object",
                        "additionalProperties": False,
                        "required": list(fields.keys()),
                        "properties": data_properties,
                    },
                },
            }
        )

    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "additionalProperties": False,
        "required": ["document_type", "blocks"],
        "properties": {
            "document_type": {"const": manifest.get("document_type")},
            "blocks": {
                "type": "array",
                "items": {"oneOf": block_variants},
            },
        },
    }


def load_request(request_json: dict[str, Any] | Path) -> dict[str, Any]:
    if isinstance(request_json, dict):
        return request_json
    import json

    with Path(request_json).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_manifest_for_validation(path: Path) -> tuple[dict[str, Any], Path]:
    manifest_path = Path(path)
    return load_manifest(manifest_path), manifest_path.parent


def _validate_slot(slot_name: str, slot: Any, manifest: dict[str, Any], issues: list[ValidationIssue]) -> None:
    path = f"master.slots.{slot_name}"
    if not isinstance(slot, dict):
        issues.append(_issue("invalid_slot", path, "Slot must be an object."))
        return
    if slot.get("role") not in SUPPORTED_SLOT_ROLES:
        issues.append(_issue("unsupported_slot_role", f"{path}.role", "Slot role must be 'body' or 'block'."))
    if not isinstance(slot.get("required"), bool):
        issues.append(_issue("invalid_required", f"{path}.required", "Slot required must be a boolean."))
    if not isinstance(slot.get("multiple"), bool):
        issues.append(_issue("invalid_multiple", f"{path}.multiple", "Slot multiple must be a boolean."))
    accepts = slot.get("accepts")
    if not isinstance(accepts, list):
        issues.append(_issue("invalid_accepts", f"{path}.accepts", "Slot accepts must be a list."))
        return
    blocks = manifest.get("blocks", {})
    for index, block_name in enumerate(accepts):
        if block_name not in blocks:
            issues.append(_issue("unknown_accepted_block", f"{path}.accepts[{index}]", f"Accepted block {block_name!r} is not defined."))


def _validate_block(block_name: str, block: Any, template_dir: Path, issues: list[ValidationIssue]) -> None:
    path = f"blocks.{block_name}"
    if not isinstance(block, dict):
        issues.append(_issue("invalid_block", path, "Block must be an object."))
        return
    template = block.get("template")
    if not template:
        issues.append(_issue("missing_block_template", f"{path}.template", "Block template is required."))
    elif not (template_dir / template).exists():
        issues.append(_issue("block_template_not_found", f"{path}.template", f"Block template not found: {template_dir / template}"))
    layout = block.get("layout", {})
    if isinstance(layout, dict):
        for key in ("page_break_before", "page_break_after"):
            if key in layout and not isinstance(layout[key], bool):
                issues.append(_issue("invalid_layout_flag", f"{path}.layout.{key}", f"Layout flag {key} must be a boolean."))
    fields = block.get("fields", {})
    if not isinstance(fields, dict):
        issues.append(_issue("invalid_fields", f"{path}.fields", "Block fields must be an object."))
        return
    for field_name, field in fields.items():
        if field.get("type") not in SUPPORTED_FIELD_TYPES:
            issues.append(_issue("unsupported_field_type", f"{path}.fields.{field_name}.type", "Field type must be 'text' or 'image'."))


def _validate_block_data(
    block_manifest: dict[str, Any],
    data: dict[str, Any],
    path: str,
    template_dir: Path,
    issues: list[ValidationIssue],
) -> None:
    for field_name, field in block_manifest.get("fields", {}).items():
        field_path = f"{path}.{field_name}"
        if field_name not in data:
            issues.append(_issue("missing_field", field_path, f"Required field {field_name!r} is missing."))
            continue
        value = data[field_name]
        if field.get("type") == "image":
            _validate_image_value(value, field_path, template_dir, issues)
        elif isinstance(value, (dict, list)):
            issues.append(_issue("invalid_text_value", field_path, f"Text field {field_name!r} must not be an object or array."))


def _validate_image_value(value: Any, path: str, template_dir: Path, issues: list[ValidationIssue]) -> None:
    if not isinstance(value, dict) or value.get("type") != "image":
        issues.append(_issue("invalid_image_value", path, "Image field must be an object with type='image'."))
        return
    image_path = value.get("path")
    if not image_path:
        issues.append(_issue("missing_image_path", f"{path}.path", "Image path is required."))
        return
    resolved = Path(image_path)
    if not resolved.is_absolute():
        resolved = template_dir.parent / resolved
    if not resolved.exists():
        issues.append(_issue("image_not_found", f"{path}.path", f"Image file not found: {resolved}"))
    for key in ("width_mm", "height_mm"):
        if key in value and not isinstance(value[key], (int, float)):
            issues.append(_issue("invalid_image_size", f"{path}.{key}", f"{key} must be a number."))


def _field_schema(field_type: str) -> dict[str, Any]:
    if field_type == "image":
        return {
            "type": "object",
            "additionalProperties": False,
            "required": ["type", "path"],
            "properties": {
                "type": {"const": "image"},
                "path": {"type": "string"},
                "width_mm": {"type": "number"},
                "height_mm": {"type": "number"},
            },
        }
    return {"type": ["string", "number", "boolean", "null"]}


def _template_dir(manifest: dict[str, Any], base_dir: Path) -> Path:
    configured = manifest.get("template_dir")
    if not configured:
        return base_dir
    path = Path(configured)
    if path.is_absolute():
        return path
    return base_dir / path if (base_dir / path).exists() else path


def _issue(code: str, path: str, message: str) -> ValidationIssue:
    return ValidationIssue(code=code, path=path, message=message)
