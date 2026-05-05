# DocuLoom Plan

## Current Goal

Build DocuLoom as a Python backend first, then wrap the stable backend with an MCP server.

The core product idea remains:

```text
Templates define structure and formatting.
LLM or user provides structured JSON.
DocuLoom validates, renders, and assembles .docx.
```

## Current Backend Scope

The backend currently supports:

1. Inspecting `.docx` templates.
2. Extracting simple Jinja-style placeholders, including placeholders split across Word runs.
3. Rendering `.docx` templates with text and image values.
4. Merging rendered `.docx` blocks.
5. Assembling final documents through a master `.docx` template with `{{p ...}}` subdoc placeholders.
6. Generating a draft manifest from a template directory.
7. Building a document from a manifest plus JSON request.

MCP integration is still out of scope for the current backend phase, but the backend APIs should be shaped so MCP tools can call them directly later.

## Stack

- Python 3.11+
- `docxtpl` for Jinja-style `.docx` rendering and subdocuments.
- `python-docx` for document manipulation such as explicit page breaks.
- `docxcompose` for merging repeated rendered blocks into a slot document.
- `PyYAML` for editable manifests.
- `pytest` for automated tests.

## Project Structure

```text
doculoom/
  __init__.py
  assembler.py
  builder.py
  cli.py
  errors.py
  manifest.py
  merger.py
  models.py
  placeholders.py
  renderer.py
  templates.py
examples/
  lab_report.json
templates/
  doculoom.yaml
  master.docx
  *.docx
tests/
  test_*.py
```

## Template Directory Model

One template directory represents one document type.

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

The `master.docx` file owns global document formatting:

- headers;
- footers;
- page numbering;
- mirrored margins;
- section settings;
- page breaks that are already encoded in the template.

The backend should avoid guessing page layout by default. Generated manifests must set:

```yaml
layout:
  page_break_before: false
  page_break_after: false
```

Users or future LLM-assisted flows can opt into explicit page breaks by editing the manifest.

## Manifest

The manifest is an editable description of a document type, not a lock file.

`inspect --write-manifest` creates a draft manifest. The draft can discover templates, placeholders, slots, and field names, but human or LLM enrichment is expected for descriptions, examples, image typing, and non-body slot wiring.

Draft generation must stay conservative:

- Do not infer semantic roles from names such as `titul`, `title`, or `conclusion`.
- Only master slots named exactly `body` or `body_block` get `role: body`.
- Every other master slot gets `role: block`.
- `role: body` accepts every block template in the directory except the master template.
- `role: block` gets `accepts: []` and must be filled by a human or LLM before build can use that slot.
- Template blocks themselves do not have roles in the generated manifest.
- Field types are limited to `text` and `image`.
- Draft generation must default every field to `type: text`. It must not infer `image`, `number`, dates, titles, names, or any other semantic type from placeholder names.

Example shape:

```yaml
version: 1
document_type: templates
description: ""
template_dir: templates

master:
  template: master.docx
  slots:
    titul_block:
      role: block
      description: ""
      accepts: []
      required: true
      multiple: false
    body_block:
      role: body
      description: ""
      accepts: [conclusion, image, paragraph, titul]
      required: true
      multiple: true
    conclusion_block:
      role: block
      description: ""
      accepts: []
      required: true
      multiple: false

blocks:
  paragraph:
    template: paragraph.docx
    layout:
      page_break_before: false
      page_break_after: false
    description: ""
    fields:
      text:
        type: text
        description: ""
        example: ""
```

Supported field types today:

- `text`
- `image`

Draft manifests always generate `text`. `image` must be set explicitly by a user, an LLM-assisted manifest enrichment step, or a future guided flow.

Image fields are passed in JSON as:

```json
{
  "type": "image",
  "path": "images/456.jpg",
  "width_mm": 120
}
```

## JSON Build Request

The JSON request describes one concrete document.

There is no separate `assembly` object. The ordered `blocks` array is the assembly. This allows arbitrary repeated body blocks.

Example:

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
      "data": {"text": "First paragraph"}
    },
    {
      "type": "image",
      "slot": "body_block",
      "data": {}
    },
    {
      "type": "paragraph",
      "slot": "body_block",
      "data": {"text": "Second paragraph"}
    },
    {
      "type": "conclusion",
      "slot": "conclusion_block",
      "data": {}
    }
  ]
}
```

Build flow:

1. Load manifest.
2. Load JSON request.
3. Validate `document_type`.
4. Validate block type exists in manifest.
5. Validate slot exists and accepts the block type.
6. Render each block in request order.
7. Group rendered blocks by master slot.
8. Merge repeated slot blocks into one temporary slot document.
9. Insert slot documents into `master.docx`.
10. Save final `.docx`.

## CLI

Inspect templates:

```powershell
python -m doculoom.cli inspect templates
```

Generate draft manifest:

```powershell
python -m doculoom.cli inspect templates --write-manifest templates\doculoom.yaml
```

Build from JSON:

```powershell
python -m doculoom.cli build examples\lab_report.json --manifest templates\doculoom.yaml --output outputs\report.docx
```

Sample hardcoded report generation still exists for quick manual smoke testing, but manifest plus JSON build is now the preferred backend workflow.

## Thin Generate API

The backend needs one thin, stable API that mirrors the future MCP wrapper:

```python
generate_document(
    manifest_path: Path,
    request_json: dict | Path,
    output_path: Path,
) -> GenerateDocumentResult
```

This function should:

1. Load the manifest.
2. Load or accept the request JSON.
3. Validate the manifest.
4. Validate the request against the manifest.
5. Return structured validation errors without raising stack traces for expected user/input problems.
6. Build the document only if validation passes.
7. Return output metadata.

Expected result shape:

```python
GenerateDocumentResult(
    ok=True,
    output_path=Path("outputs/report.docx"),
    issues=[],
    warnings=[],
)
```

Failure shape:

```python
GenerateDocumentResult(
    ok=False,
    output_path=None,
    issues=[
        ValidationIssue(
            code="slot_does_not_accept_block",
            path="blocks[2].slot",
            message="Slot 'conclusion_block' does not accept block type 'image'.",
        )
    ],
    warnings=[],
)
```

This API is the direct precursor to the MCP tool:

```text
generate_document(manifest_path, request_json, output_path)
```

## Validation Layer

Validation must be dynamic and manifest-driven.

### Manifest Validation

`validate_manifest(manifest, base_dir) -> ValidationResult`

Must check:

- `version` exists and is supported.
- `document_type` exists.
- `template_dir` exists.
- `master.template` exists.
- `master.slots` exists.
- each slot has `role: body | block`.
- each slot has boolean `required` and `multiple`.
- every `accepts` entry references an existing block.
- every block template exists.
- every block field has `type: text | image`.
- layout flags, if present, are booleans.

### Build Request Validation

`validate_build_request(manifest, request, base_dir) -> ValidationResult`

Must check:

- request `document_type` matches manifest.
- request has ordered `blocks`.
- each block has `type`, `slot`, and `data`.
- block `type` exists in manifest.
- slot exists in manifest.
- slot `accepts` includes the block type.
- a `multiple: false` slot is not used more than once.
- required slots are present.
- required template placeholders are present in block `data`.
- text fields receive scalar/string-compatible values.
- image fields receive `{type: "image", path: "...", width_mm?, height_mm?}`.
- image paths exist.

Expected user/input errors should return validation issues, not raw exceptions or stack traces.

Issue shape:

```json
{
  "code": "missing_field",
  "path": "blocks[0].data.student_fullname",
  "message": "Required field 'student_fullname' is missing."
}
```

## Request JSON Schema

The backend should generate a JSON Schema from the dynamic manifest:

```python
generate_request_schema(manifest) -> dict
```

The schema should describe:

- root `document_type`;
- ordered `blocks` array;
- block variants based on known manifest block types;
- allowed `slot` values;
- per-block `data` fields;
- `text` fields as strings;
- `image` fields as objects with:
  - `type: "image"`;
  - `path`;
  - optional `width_mm`;
  - optional `height_mm`.

This schema will be used by future MCP clients and LLM prompts to produce valid build requests.

## Backend Requirements Before MCP

Before adding the MCP wrapper, the backend should provide stable, structured operations:

1. `inspect_template_dir(template_dir) -> manifest_draft`
2. `load_manifest(path) -> manifest`
3. `validate_manifest(manifest) -> validation_result`
4. `generate_json_schema(manifest) -> schema`
5. `validate_build_request(manifest, request) -> validation_result`
6. `generate_document(manifest_path, request_json, output_path) -> GenerateDocumentResult`
7. `build_document(manifest_path, request_path, output_path) -> Path` as a lower-level implementation detail
8. structured errors with machine-readable details

These map cleanly to future MCP tools.

## Future MCP Shape

Optimistic MCP server tools:

- `list_document_types`
- `inspect_document_type`
- `generate_manifest_draft`
- `validate_manifest`
- `get_build_request_schema`
- `validate_build_request`
- `generate_document`

The most important tool is the stable fallback:

```text
generate_document(manifest_path, request_json, output_path)
```

Dynamic tools such as `generate_lab_report` can be added later, but the stable generic tool must remain the core API because MCP clients differ in dynamic tool refresh behavior.

MCP elicitation can later help fill missing manifest metadata such as `description`, `example`, and ambiguous field types. It must remain optional, with chat fallback.

## Next Recommended Work

1. Add `generate_document(...)` thin API.
2. Remove all field-type guessing from manifest draft generation. Only body-slot detection remains.
3. Add manifest validation.
4. Add build request validation.
5. Add JSON Schema generation from manifest.
6. Route CLI `build` through `generate_document` so user errors print cleanly.
7. Only then add the MCP server wrapper.

## Deferred

- MCP server wrapper.
- Dynamic MCP tools.
- MCP elicitation.
- Lock file / frozen schema mode.
- Advanced Jinja support: loops, filters, conditionals.
- Flow without templates and without manifest, based only on an example `.docx`.
- PDF export.
- Web UI.
