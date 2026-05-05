from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class TemplateBlock:
    template_name: str
    block_name: str
    path: Path
    is_master: bool = False


@dataclass(frozen=True)
class Placeholder:
    name: str
    raw: str
    source_path: Path
    kind: str = "variable"


@dataclass(frozen=True)
class DocxImage:
    path: Path
    width_mm: float | None = None
    height_mm: float | None = None


@dataclass(frozen=True)
class ValidationIssue:
    code: str
    path: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return {
            "code": self.code,
            "path": self.path,
            "message": self.message,
        }


@dataclass(frozen=True)
class ValidationResult:
    issues: list[ValidationIssue]
    warnings: list[ValidationIssue]

    @property
    def ok(self) -> bool:
        return not self.issues


@dataclass(frozen=True)
class GenerateDocumentResult:
    ok: bool
    output_path: Path | None
    issues: list[ValidationIssue]
    warnings: list[ValidationIssue]
    metadata: dict[str, Any] | None = None
