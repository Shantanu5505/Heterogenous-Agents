import re
import zlib
from pathlib import Path
from typing import Any


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    """Extract readable text from PDF bytes using pypdf if available, else pure-Python stream parsing."""
    try:
        import io
        import pypdf  # type: ignore

        reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    except ImportError:
        pass

    chunks: list[str] = []
    # Decompress any FlateDecode streams and extract literal strings (...)
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf_bytes, re.DOTALL):
        stream_data = match.group(1)
        for candidate in (stream_data,):
            try:
                decompressed = zlib.decompress(candidate)
            except zlib.error:
                decompressed = candidate
            text_ops = re.findall(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)\s*Tj", decompressed)
            for raw in text_ops:
                decoded = raw.replace(rb"\(", b"(").replace(rb"\)", b")").replace(rb"\\", b"\\")
                chunks.append(decoded.decode("latin-1", errors="ignore"))

            tj_arrays = re.findall(rb"\[(.*?)\]\s*TJ", decompressed, re.DOTALL)
            for arr in tj_arrays:
                parts = re.findall(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)", arr)
                line = "".join(p.decode("latin-1", errors="ignore") for p in parts)
                if line.strip():
                    chunks.append(line)

    if not chunks:
        # Fallback: extract any parenthesized text directly
        for raw in re.findall(rb"\(([^()]{3,})\)", pdf_bytes):
            chunks.append(raw.decode("latin-1", errors="ignore"))

    return "\n".join(chunks).strip()


def parse_policy_constraints(text: str, agent_id: str) -> dict[str, Any]:
    """Parse numeric budget, currency, and verification constraints from extracted PDF text."""
    constraints: dict[str, Any] = {
        "agent_id": agent_id.upper(),
        "raw_text": text,
    }

    def _find_amount(patterns: list[str]) -> float | None:
        for pat in patterns:
            m = re.search(pat, text, re.IGNORECASE)
            if m:
                return float(m.group(1).replace(",", ""))
        return None

    min_amt = _find_amount([
        r"min(?:imum)?[_\s]*(?:budget|acceptable|amount)?\s*[:=]\s*\$?\s*([\d,]+(?:\.\d+)?)",
        r"floor\s*[:=]\s*\$?\s*([\d,]+(?:\.\d+)?)",
    ])
    max_amt = _find_amount([
        r"max(?:imum)?[_\s]*(?:budget|acceptable|verified[_\s]*amount|amount)?\s*[:=]\s*\$?\s*([\d,]+(?:\.\d+)?)",
        r"ceiling\s*[:=]\s*\$?\s*([\d,]+(?:\.\d+)?)",
    ])

    currencies = tuple(dict.fromkeys(re.findall(r"\b(USD|EUR|GBP)\b", text.upper())))
    if not currencies:
        currencies = ("USD",)

    if min_amt is not None:
        constraints["min_amount"] = min_amt
    if max_amt is not None:
        constraints["max_amount"] = max_amt
    constraints["supported_currencies"] = list(currencies)

    req_match = re.search(r"required[_\s]*fields?\s*[:=]\s*([a-zA-Z0-9_, \t]+)", text, re.IGNORECASE)
    if req_match:
        fields = [f.strip() for f in req_match.group(1).split(",") if f.strip()]
        if fields:
            constraints["required_fields"] = fields

    return constraints


def build_simple_pdf(lines: list[str]) -> bytes:
    """Create a valid minimal single-page PDF containing the given text lines."""
    escaped = [
        line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        for line in lines
    ]
    stream_lines = ["BT", "/F1 12 Tf", "50 750 Td", "18 TL"]
    for i, line in enumerate(escaped):
        if i == 0:
            stream_lines.append(f"({line}) Tj")
        else:
            stream_lines.append(f"T* ({line}) Tj")
    stream_lines.append("ET")
    stream_bytes = "\n".join(stream_lines).encode("latin-1")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n",
        f"4 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("latin-1")
        + stream_bytes
        + b"\nendstream\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    pdf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("latin-1"))

    pdf.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1")
    )
    return bytes(pdf)


def ensure_sample_pdfs(policies_dir: Path) -> dict[str, Path]:
    """Ensure sample organization policy PDFs exist inside negotiation_arena/policies/."""
    policies_dir.mkdir(parents=True, exist_ok=True)
    specs = {
        "ALPHA": [
            "Alpha Institution - Procurement & Negotiation Policy",
            "Framework: LangGraph-Style",
            "min_budget: 10000 USD",
            "max_budget: 60000 USD",
            "supported_currencies: USD, EUR",
        ],
        "BETA": [
            "Beta Institution - Payment & Settlement Policy",
            "Framework: CrewAI-Style",
            "min_acceptable: 40000 USD",
            "max_acceptable: 80000 USD",
            "supported_currencies: USD",
        ],
        "GAMMA": [
            "Gamma Institution - Evidence & Compliance Policy",
            "Framework: AutoGen-Style",
            "required_fields: amount, currency",
            "max_verified_amount: 100000 USD",
            "supported_currencies: USD, EUR",
        ],
    }
    paths: dict[str, Path] = {}
    for agent_id, lines in specs.items():
        path = policies_dir / f"{agent_id.lower()}_org_policy.pdf"
        if not path.exists():
            path.write_bytes(build_simple_pdf(lines))
        paths[agent_id] = path
    return paths
