import shutil
from pathlib import Path

from doculoom.errors import DocumentMergeError


def merge_documents(input_paths: list[Path], output_path: Path) -> Path:
    if not input_paths:
        raise DocumentMergeError("Cannot merge an empty document list")

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    if len(input_paths) == 1:
        shutil.copyfile(input_paths[0], output)
        return output

    from docx import Document
    from docxcompose.composer import Composer

    base = Document(input_paths[0])
    composer = Composer(base)
    for path in input_paths[1:]:
        composer.append(Document(path))
    composer.save(output)
    return output
