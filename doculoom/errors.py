from pathlib import Path


class DocuLoomError(Exception):
    """Base exception for DocuLoom backend errors."""


class TemplateNotFoundError(DocuLoomError):
    def __init__(self, path: Path):
        self.path = path
        super().__init__(f"Template not found: {path}")


class PlaceholderParseError(DocuLoomError):
    def __init__(self, path: Path, message: str):
        self.path = path
        super().__init__(f"Could not parse placeholders in {path}: {message}")


class MissingPlaceholderValueError(DocuLoomError):
    def __init__(self, template_path: Path, missing: list[str]):
        self.template_path = template_path
        self.missing = missing
        names = ", ".join(missing)
        super().__init__(f"Missing placeholder values for {template_path}: {names}")


class DocumentAssemblyError(DocuLoomError):
    def __init__(self, message: str):
        super().__init__(message)


class DocumentMergeError(DocuLoomError):
    def __init__(self, message: str):
        super().__init__(message)
