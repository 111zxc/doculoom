from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from doculoom.placeholders import extract_placeholders
from doculoom.templates import list_template_blocks


def create_manifest_draft(template_dir: Path) -> dict[str, Any]:
    root = Path(template_dir)
    blocks = list_template_blocks(root)
    master = next((block for block in blocks if block.is_master), None)
    regular_blocks = [block for block in blocks if not block.is_master]

    manifest: dict[str, Any] = {
        "version": 1,
        "document_type": root.name,
        "description": "",
        "template_dir": str(root),
        "master": {
            "template": master.path.name if master else "",
            "slots": {},
        },
        "blocks": {},
    }

    if master:
        for placeholder in extract_placeholders(master.path):
            if placeholder.kind != "subdoc":
                continue
            role = _slot_role(placeholder.name)
            manifest["master"]["slots"][placeholder.name] = {
                "role": role,
                "description": "",
                "accepts": _accepted_blocks(role, regular_blocks),
                "required": True,
                "multiple": role == "body",
            }

    for block in regular_blocks:
        manifest["blocks"][block.block_name] = {
            "template": block.path.name,
            "layout": _default_layout(),
            "description": "",
            "fields": {
                placeholder.name: {
                    "type": "text",
                    "description": "",
                    "example": "",
                }
                for placeholder in extract_placeholders(block.path)
                if placeholder.kind == "variable"
            },
        }

    return manifest


def load_manifest(path: Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    return data or {}


def save_manifest(manifest: dict[str, Any], path: Path) -> Path:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as handle:
        yaml.safe_dump(manifest, handle, allow_unicode=True, sort_keys=False)
    return output


def _slot_role(name: str) -> str:
    return "body" if name in {"body", "body_block"} else "block"


def _accepted_blocks(role: str, blocks: list[Any]) -> list[str]:
    if role != "body":
        return []
    return sorted(block.block_name for block in blocks)


def _default_layout() -> dict[str, bool]:
    return {
        "page_break_before": False,
        "page_break_after": False,
    }
