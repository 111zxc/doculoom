from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from doculoom.assembler import assemble_document
from doculoom.builder import build_document
from doculoom.generate import generate_document
from doculoom.manifest import create_manifest_draft, save_manifest
from doculoom.merger import merge_documents
from doculoom.models import DocxImage
from doculoom.placeholders import extract_placeholders
from doculoom.renderer import render_template
from doculoom.templates import list_template_blocks


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="doculoom")
    subparsers = parser.add_subparsers(dest="command", required=True)

    inspect_parser = subparsers.add_parser("inspect", help="Inspect .docx templates")
    inspect_parser.add_argument("templates", type=Path)
    inspect_parser.add_argument(
        "--write-manifest",
        nargs="?",
        default=False,
        const=None,
        type=Path,
        help="Write a draft doculoom.yaml manifest. Defaults to <templates>/doculoom.yaml.",
    )

    build_parser = subparsers.add_parser("build", help="Build a document from a JSON request")
    build_parser.add_argument("request", type=Path)
    build_parser.add_argument("--manifest", type=Path, required=True)
    build_parser.add_argument("--output", type=Path, required=True)

    sample_parser = subparsers.add_parser(
        "sample-report",
        help="Build a sample report from templates/master.docx",
    )
    sample_parser.add_argument("--templates", type=Path, default=Path("templates"))
    sample_parser.add_argument("--image", type=Path, default=Path("images/456.jpg"))
    sample_parser.add_argument("--output", type=Path, default=Path("outputs/sample-report.docx"))
    sample_parser.add_argument("--workdir", type=Path, default=Path("outputs/rendered"))

    args = parser.parse_args(argv)

    if args.command == "inspect":
        return _inspect(args.templates, args.write_manifest)
    if args.command == "build":
        return _build(args.manifest, args.request, args.output)
    if args.command == "sample-report":
        return _sample_report(args.templates, args.image, args.output, args.workdir)

    parser.error(f"Unknown command: {args.command}")
    return 2


def _inspect(templates_dir: Path, manifest_path: Path | None | bool = False) -> int:
    for block in list_template_blocks(templates_dir):
        marker = " master" if block.is_master else ""
        print(f"{block.block_name}{marker}: {block.path}")
        placeholders = extract_placeholders(block.path)
        if not placeholders:
            print("  placeholders: none")
            continue
        print("  placeholders:")
        for placeholder in placeholders:
            print(f"    - {placeholder.name} ({placeholder.kind})")
    if manifest_path is not False:
        output = Path(manifest_path) if manifest_path is not None else templates_dir / "doculoom.yaml"
        save_manifest(create_manifest_draft(templates_dir), output)
        print(f"Manifest: {output}")
    return 0


def _build(manifest_path: Path, request_path: Path, output_path: Path) -> int:
    result = generate_document(manifest_path, request_path, output_path)
    if not result.ok:
        for issue in result.issues:
            print(f"{issue.code}: {issue.path}: {issue.message}")
        return 1
    print(f"Generated: {result.output_path}")
    return 0


def _sample_report(templates_dir: Path, image_path: Path, output_path: Path, workdir: Path) -> int:
    workdir.mkdir(parents=True, exist_ok=True)

    titul = render_template(
        templates_dir / "titul.docx",
        {
            "faculty_title": "Институт информационных технологий",
            "kafedra_title": "Кафедра программной инженерии",
            "pr_number": "1",
            "discipline_title": "Инструментальные средства разработки ПО",
            "group": "ИКМО-01-25",
            "student_fullname": "Тестовый Студент",
            "teacher_fullname": "Тестовый Преподаватель",
            "day": "5",
            "month": "мая",
            "year": "2026",
        },
        workdir / "titul.docx",
    )
    paragraph = render_template(
        templates_dir / "paragraph.docx",
        {"text": "Это тестовый абзац, собранный backend-ядром DocuLoom."},
        workdir / "paragraph.docx",
    )
    image = render_template(
        templates_dir / "image.docx",
        {
            "image_description": "Ниже расположен тестовый блок рисунка.",
            "image_source": DocxImage(image_path, width_mm=120),
            "image_number": "1",
            "image_title": "Пример подписи к рисунку",
        },
        workdir / "image.docx",
    )
    conclusion = render_template(
        templates_dir / "conclusion.docx",
        {"conclusion_text": "Тестовая сборка документа выполнена успешно."},
        workdir / "conclusion.docx",
    )

    body = merge_documents([paragraph, image], workdir / "body.docx")
    output = assemble_document(
        templates_dir / "master.docx",
        {
            "titul_block": titul,
            "body_block": body,
            "conclusion_block": conclusion,
        },
        output_path,
    )

    print(f"Generated: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
