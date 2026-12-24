"""Writes small PDF files with text of a chosen size at a chosen height."""

from __future__ import annotations

from pathlib import Path

Line = tuple[float, float, str]


def write_pdf(path: Path, pages: list[list[Line]]) -> str:
    """
    Write a PDF in one font.

    Args:
        path: File to write.
        pages: For each page its lines, as font size, height above the bottom and text.

    Returns:
        The path as text.
    """
    kids = " ".join(f"{4 + 2 * number} 0 R" for number in range(len(pages)))
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    for number, lines in enumerate(pages):
        content = "\n".join(f"BT /F1 {size} Tf 50 {height} Td ({_escape(text)}) Tj ET" for size, height, text in lines)
        objects += [
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {5 + 2 * number} 0 R >>",
            f"<< /Length {len(content)} >>\nstream\n{content}\nendstream",
        ]
    data = "%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(data))
        data += f"{number} 0 obj\n{body}\nendobj\n"
    start = len(data)
    entries = "".join(f"{offset:010} 00000 n \n" for offset in offsets)
    data += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n{entries}"
    data += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n"
    path.write_bytes(data.encode("latin-1"))
    return str(path)


def _escape(text: str) -> str:
    """
    Escape the characters that end a PDF string.
    """
    return text.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")
