from pathlib import Path
from zipfile import ZipFile

import yaml

from doculoom.cli import main


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "templates"
OUTPUTS = ROOT / "test_outputs" / "cli"


def test_cli_inspect_prints_template_blocks_and_placeholders(capsys):
    exit_code = main(["inspect", str(FIXTURES)])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "master" in captured.out
    assert "titul_block" in captured.out
    assert "paragraph" in captured.out
    assert "text" in captured.out


def test_cli_sample_report_builds_docx():
    output_path = OUTPUTS / "sample-report.docx"

    exit_code = main(
        [
            "sample-report",
            "--templates",
            str(FIXTURES),
            "--image",
            str(ROOT / "tests" / "fixtures" / "456.jpg"),
            "--output",
            str(output_path),
        ]
    )

    assert exit_code == 0
    assert output_path.exists()


def test_cli_inspect_can_write_manifest():
    manifest_path = OUTPUTS / "doculoom.yaml"

    exit_code = main(["inspect", str(FIXTURES), "--write-manifest", str(manifest_path)])

    assert exit_code == 0
    assert manifest_path.exists()
    assert "body_block" in manifest_path.read_text(encoding="utf-8")


def test_cli_build_generates_docx_from_json_request():
    manifest_path = OUTPUTS / "doculoom.yaml"
    request_path = OUTPUTS / "request.json"
    output_path = OUTPUTS / "built-from-json.docx"
    main(["inspect", str(FIXTURES), "--write-manifest", str(manifest_path)])
    manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    manifest["master"]["slots"]["titul_block"]["accepts"] = ["titul"]
    manifest["master"]["slots"]["conclusion_block"]["accepts"] = ["conclusion"]
    manifest_path.write_text(
        yaml.safe_dump(manifest, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    request_path.write_text(
        """
{
  "document_type": "templates",
  "blocks": [
    {
      "type": "titul",
      "slot": "titul_block",
      "data": {
        "faculty_title": "Институт тестирования",
        "kafedra_title": "Кафедра документов",
        "pr_number": "1",
        "discipline_title": "Автоматизация документов",
        "group": "ИКБО-01-25",
        "student_fullname": "Иванов И.И.",
        "teacher_fullname": "Петров П.П.",
        "day": "5",
        "month": "мая",
        "year": "2026"
      }
    },
    {"type": "paragraph", "slot": "body_block", "data": {"text": "Текст из JSON"}},
    {"type": "conclusion", "slot": "conclusion_block", "data": {"conclusion_text": "Вывод из JSON"}}
  ]
}
""".strip(),
        encoding="utf-8",
    )

    exit_code = main(
        [
            "build",
            str(request_path),
            "--manifest",
            str(manifest_path),
            "--output",
            str(output_path),
        ]
    )

    assert exit_code == 0
    with ZipFile(output_path) as archive:
        assert "word/document.xml" in archive.namelist()
