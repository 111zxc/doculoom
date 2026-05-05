from __future__ import annotations

from pathlib import Path
from typing import Any

from doculoom.builder import build_document_from_data
from doculoom.manifest import load_manifest
from doculoom.models import GenerateDocumentResult, ValidationIssue
from doculoom.validation import (
    load_request,
    validate_build_request,
    validate_manifest,
)


def generate_document(
    manifest_path: Path,
    request_json: dict[str, Any] | Path,
    output_path: Path,
) -> GenerateDocumentResult:
    manifest_file = Path(manifest_path)
    try:
        manifest = load_manifest(manifest_file)
        request = load_request(request_json)
    except Exception as exc:
        return GenerateDocumentResult(
            ok=False,
            output_path=None,
            issues=[
                ValidationIssue(
                    code="input_load_failed",
                    path="",
                    message=str(exc),
                )
            ],
            warnings=[],
        )

    manifest_result = validate_manifest(manifest, manifest_file.parent)
    if not manifest_result.ok:
        return GenerateDocumentResult(
            ok=False,
            output_path=None,
            issues=manifest_result.issues,
            warnings=manifest_result.warnings,
        )

    request_result = validate_build_request(manifest, request, manifest_file.parent)
    if not request_result.ok:
        return GenerateDocumentResult(
            ok=False,
            output_path=None,
            issues=request_result.issues,
            warnings=request_result.warnings,
        )

    try:
        output = Path(output_path)
        workdir = output.parent / ".doculoom-build" / output.stem
        template_dir = _template_dir(manifest, manifest_file.parent)
        result_path = build_document_from_data(manifest, request, template_dir, output, workdir)
    except Exception as exc:
        return GenerateDocumentResult(
            ok=False,
            output_path=None,
            issues=[
                ValidationIssue(
                    code="build_failed",
                    path="",
                    message=str(exc),
                )
            ],
            warnings=[],
        )

    return GenerateDocumentResult(
        ok=True,
        output_path=result_path,
        issues=[],
        warnings=[],
        metadata={"manifest_path": str(manifest_file)},
    )


def _template_dir(manifest: dict[str, Any], base_dir: Path) -> Path:
    configured = manifest.get("template_dir")
    if not configured:
        return base_dir
    path = Path(configured)
    if path.is_absolute():
        return path
    return base_dir / path if (base_dir / path).exists() else path
