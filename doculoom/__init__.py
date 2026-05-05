"""DocuLoom backend package."""

from doculoom.assembler import assemble_document
from doculoom.builder import build_document
from doculoom.generate import generate_document
from doculoom.manifest import create_manifest_draft, load_manifest, save_manifest
from doculoom.validation import (
    generate_request_schema,
    validate_build_request,
    validate_manifest,
)
from doculoom.placeholders import extract_placeholders
from doculoom.renderer import render_template
from doculoom.templates import list_template_blocks

__all__ = [
    "assemble_document",
    "build_document",
    "create_manifest_draft",
    "extract_placeholders",
    "generate_document",
    "generate_request_schema",
    "list_template_blocks",
    "load_manifest",
    "render_template",
    "save_manifest",
    "validate_build_request",
    "validate_manifest",
]
