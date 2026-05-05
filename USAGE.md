# DocuLoom Usage

DocuLoom is currently a Python backend and CLI for generating `.docx` documents from:

- a template directory;
- an editable `doculoom.yaml` manifest;
- a JSON build request.

The backend is intentionally shaped so the same operations can later be exposed through MCP tools.

## Install

From the repository root:

```powershell
python -m pip install -e .
```

Run tests:

```powershell
python -m pytest -p no:cacheprovider
```

## Template Directory

One directory represents one document type.

Example:

```text
templates/
  doculoom.yaml
  master.docx
  titul.docx
  paragraph.docx
  image.docx
  conclusion.docx
```

`master.docx` uses `docxtpl` subdoc placeholders:

```jinja
{{p titul_block }}
{{p body_block }}
{{p conclusion_block }}
```

`body` or `body_block` is treated as the repeated body container. Other master placeholders are generated as single-block slots and must be wired manually in the manifest.

## CLI

Inspect templates:

```powershell
python -m doculoom.cli inspect templates
```

Generate a draft manifest:

```powershell
python -m doculoom.cli inspect templates --write-manifest templates\doculoom.yaml
```

Build a document from JSON:

```powershell
python -m doculoom.cli build examples\lab_report.json --manifest templates\doculoom.yaml --output outputs\report.docx
```

Generate a hardcoded sample report:

```powershell
python -m doculoom.cli sample-report --templates templates --image images\456.jpg --output outputs\sample-report.docx
```

## Manifest Draft Rules

Draft generation is conservative:

- only `body` and `body_block` become `role: body`;
- all other master slots become `role: block`;
- body slots accept every block template except the master template;
- block slots get `accepts: []` and must be filled manually or by an LLM-assisted flow;
- every field defaults to `type: text`;
- `image` must be set explicitly in the manifest;
- page breaks default to `false`.

Supported field types:

- `text`
- `image`

Image JSON value:

```json
{
  "type": "image",
  "path": "images/456.jpg",
  "width_mm": 120
}
```

## JSON Request

The ordered `blocks` array is the assembly model. Repeated body blocks are allowed.

```json
{
  "document_type": "templates",
  "blocks": [
    {
      "type": "titul",
      "slot": "titul_block",
      "data": {}
    },
    {
      "type": "paragraph",
      "slot": "body_block",
      "data": {
        "text": "First paragraph"
      }
    },
    {
      "type": "image",
      "slot": "body_block",
      "data": {
        "image_description": "Image block",
        "image_source": {
          "type": "image",
          "path": "images/456.jpg",
          "width_mm": 120
        },
        "image_number": "1",
        "image_title": "Example image"
      }
    }
  ]
}
```

## Public Backend API

Generate a document with validation:

```python
from pathlib import Path
from doculoom import generate_document

result = generate_document(
    manifest_path=Path("templates/doculoom.yaml"),
    request_json=Path("examples/lab_report.json"),
    output_path=Path("outputs/report.docx"),
)

if not result.ok:
    for issue in result.issues:
        print(issue.code, issue.path, issue.message)
```

Create a draft manifest:

```python
from doculoom import create_manifest_draft, save_manifest

manifest = create_manifest_draft(Path("templates"))
save_manifest(manifest, Path("templates/doculoom.yaml"))
```

Validate a manifest:

```python
from doculoom import load_manifest, validate_manifest

manifest = load_manifest(Path("templates/doculoom.yaml"))
result = validate_manifest(manifest, Path.cwd())
```

Validate a build request:

```python
from doculoom import validate_build_request

result = validate_build_request(manifest, request, Path.cwd())
```

Generate a JSON Schema for requests:

```python
from doculoom import generate_request_schema

schema = generate_request_schema(manifest)
```

Lower-level APIs are also available:

- `list_template_blocks(template_dir)`
- `extract_placeholders(docx_path)`
- `render_template(template_path, data, output_path)`
- `merge_documents(input_paths, output_path)`
- `assemble_document(master_template_path, blocks, output_path)`
- `build_document(manifest_path, request_path, output_path)`

For future MCP integration, `generate_document(...)` should be treated as the stable backend entry point.
