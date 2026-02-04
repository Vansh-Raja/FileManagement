from __future__ import annotations

from pathlib import Path

from .clean import clean_text


def _iter_table_text(table) -> list[str]:
    lines: list[str] = []
    for row in table.rows:
        cells = []
        for cell in row.cells:
            txt = (cell.text or "").strip()
            cells.append(txt)
        lines.append("\t".join(cells).rstrip())
    return lines


def _section_block(title: str, lines: list[str]) -> str:
    if not lines:
        return ""
    return "\n\n" + f"===== {title} =====" + "\n\n" + "\n".join(lines)


def extract_docx_file(path: Path) -> str:
    try:
        import docx  # python-docx
    except Exception as e:
        raise RuntimeError("python-docx is not installed") from e

    doc = docx.Document(str(path))
    parts: list[str] = []

    # Headers/footers (best-effort)
    header_lines: list[str] = []
    footer_lines: list[str] = []
    try:
        for section in doc.sections:
            hdr = section.header
            for p in hdr.paragraphs:
                header_lines.append((p.text or "").rstrip())
            for t in hdr.tables:
                header_lines.extend(_iter_table_text(t))

            ftr = section.footer
            for p in ftr.paragraphs:
                footer_lines.append((p.text or "").rstrip())
            for t in ftr.tables:
                footer_lines.extend(_iter_table_text(t))
    except Exception:
        # Ignore header/footer failures
        pass

    body_lines: list[str] = []
    for p in doc.paragraphs:
        body_lines.append((p.text or "").rstrip())

    table_lines: list[str] = []
    for t in doc.tables:
        table_lines.extend(_iter_table_text(t))

    text = ""
    text += _section_block("HEADER", [l for l in header_lines if l is not None])
    text += _section_block("BODY", [l for l in body_lines if l is not None])
    text += _section_block("TABLES", [l for l in table_lines if l is not None])
    text += _section_block("FOOTER", [l for l in footer_lines if l is not None])
    return clean_text(text)
