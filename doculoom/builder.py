from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from doculoom.assembler import assemble_document
from doculoom.errors import DocumentAssemblyError
from doculoom.manifest import load_manifest
from doculoom.merger import merge_documents
from doculoom.models import DocxImage
from doculoom.renderer import render_template


def build_document(manifest_path: Path, request_path: Path, output_path: Path) -> Path:
    manifest_file = Path(manifest_path)
    request_file = Path(request_path)
    manifest = load_manifest(manifest_file)
    request = _load_request(request_file)
    template_dir = _template_dir(manifest, manifest_file)
    workdir = Path(output_path).parent / ".doculoom-build" / Path(output_path).stem
    return build_document_from_data(manifest, request, template_dir, output_path, workdir)


def build_document_from_data(
    manifest: dict[str, Any],
    request: dict[str, Any],
    template_dir: Path,
    output_path: Path,
    workdir: Path,
) -> Path:
    if request.get("document_type") != manifest.get("document_type"):
        raise DocumentAssemblyError(
            f"Request document_type {request.get('document_type')!r} does not match "
            f"manifest document_type {manifest.get('document_type')!r}"
        )

    rendered_by_slot: dict[str, list[Path]] = {}
    work = Path(workdir)
    work.mkdir(parents=True, exist_ok=True)

    for index, block_request in enumerate(request.get("blocks", []), start=1):
        block_type = block_request["type"]
        slot = block_request["slot"]
        block_manifest = _block_manifest(manifest, block_type)
        _validate_slot_accepts(manifest, slot, block_type)

        data = _prepare_block_data(block_request.get("data", {}), block_manifest, template_dir)
        rendered = render_template(
            Path(template_dir) / block_manifest["template"],
            data,
            work / f"{index:03d}-{block_type}.docx",
        )
        rendered = _apply_layout(rendered, block_manifest.get("layout", {}), work, index, block_type)
        rendered_by_slot.setdefault(slot, []).append(rendered)

    slot_documents = {
        slot: _combine_slot_documents(paths, work / f"slot-{slot}.docx")
        for slot, paths in rendered_by_slot.items()
    }
    master_template = Path(template_dir) / manifest["master"]["template"]
    return assemble_document(master_template, slot_documents, output_path)


def _load_request(path: Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _template_dir(manifest: dict[str, Any], manifest_path: Path) -> Path:
    configured = manifest.get("template_dir")
    if not configured:
        return manifest_path.parent
    path = Path(configured)
    if path.is_absolute():
        return path
    return path


def _block_manifest(manifest: dict[str, Any], block_type: str) -> dict[str, Any]:
    try:
        return manifest["blocks"][block_type]
    except KeyError as exc:
        raise DocumentAssemblyError(f"Unknown block type: {block_type}") from exc


def _validate_slot_accepts(manifest: dict[str, Any], slot: str, block_type: str) -> None:
    try:
        slot_manifest = manifest["master"]["slots"][slot]
    except KeyError as exc:
        raise DocumentAssemblyError(f"Unknown master slot: {slot}") from exc
    if block_type not in slot_manifest.get("accepts", []):
        raise DocumentAssemblyError(f"Slot {slot!r} does not accept block type {block_type!r}")


def _prepare_block_data(
    data: dict[str, Any],
    block_manifest: dict[str, Any],
    template_dir: Path,
) -> dict[str, Any]:
    result = dict(data)
    for field_name, field_manifest in block_manifest.get("fields", {}).items():
        if field_manifest.get("type") != "image" or field_name not in result:
            continue
        value = result[field_name]
        if isinstance(value, dict) and value.get("type") == "image":
            image_path = Path(value["path"])
            if not image_path.is_absolute():
                image_path = Path(template_dir).parent / image_path
            result[field_name] = DocxImage(
                image_path,
                width_mm=value.get("width_mm"),
                height_mm=value.get("height_mm"),
            )
    return result


def _combine_slot_documents(paths: list[Path], output_path: Path) -> Path:
    if len(paths) == 1:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(paths[0], output_path)
        return output_path
    return merge_documents(paths, output_path)


def _apply_layout(
    rendered_path: Path,
    layout: dict[str, Any],
    workdir: Path,
    index: int,
    block_type: str,
) -> Path:
    if not layout.get("page_break_before") and not layout.get("page_break_after"):
        return rendered_path

    from docx import Document
    from docx.enum.text import WD_BREAK

    document = Document(rendered_path)
    if layout.get("page_break_before"):
        first = document.paragraphs[0] if document.paragraphs else document.add_paragraph()
        first.insert_paragraph_before().add_run().add_break(WD_BREAK.PAGE)
    if layout.get("page_break_after"):
        document.add_page_break()

    output_path = workdir / f"{index:03d}-{block_type}-layout.docx"
    document.save(output_path)
    return output_path
