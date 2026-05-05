from __future__ import annotations

import re
from pathlib import Path
from zipfile import BadZipFile, ZipFile
from xml.etree import ElementTree

from doculoom.errors import PlaceholderParseError, TemplateNotFoundError
from doculoom.models import Placeholder

WORD_TEXT = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"
PLACEHOLDER_RE = re.compile(r"\{\{\s*(?:(p)\s+)?([A-Za-z_][A-Za-z0-9_.]*)\s*\}\}")


def extract_placeholders(docx_path: Path) -> list[Placeholder]:
    path = Path(docx_path)
    if not path.exists():
        raise TemplateNotFoundError(path)

    seen: set[tuple[str, str]] = set()
    placeholders: list[Placeholder] = []

    try:
        with ZipFile(path) as archive:
            xml_names = [
                name
                for name in archive.namelist()
                if name.startswith("word/")
                and name.endswith(".xml")
                and not name.startswith("word/_rels/")
            ]
            for xml_name in xml_names:
                text = _extract_text(archive.read(xml_name), path)
                for match in PLACEHOLDER_RE.finditer(text):
                    kind = "subdoc" if match.group(1) == "p" else "variable"
                    name = match.group(2)
                    key = (kind, name)
                    if key in seen:
                        continue
                    seen.add(key)
                    placeholders.append(
                        Placeholder(
                            name=name,
                            raw=match.group(0),
                            source_path=path,
                            kind=kind,
                        )
                    )
    except BadZipFile as exc:
        raise PlaceholderParseError(path, "file is not a valid .docx archive") from exc

    return placeholders


def _extract_text(xml: bytes, path: Path) -> str:
    try:
        root = ElementTree.fromstring(xml)
    except ElementTree.ParseError as exc:
        raise PlaceholderParseError(path, str(exc)) from exc
    return "".join(node.text or "" for node in root.iter(WORD_TEXT))
