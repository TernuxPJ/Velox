"""Multipart file uploads, FileStorage & secure_filename (Werkzeug parity)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

_SAFE_RE = re.compile(r"[^A-Za-z0-9._-]+")


def secure_filename(filename: str) -> str:
    name = Path(filename.replace("\\", "/")).name.strip()
    cleaned = re.sub(r"_+\.", ".", _SAFE_RE.sub("_", name)).strip("._")
    return cleaned or "upload"


@dataclass
class FileStorage:
    filename: str
    content_type: str
    stream: bytes

    @property
    def size(self) -> int:
        return len(self.stream)

    def read(self) -> bytes:
        return self.stream

    def save(self, dst: str | Path) -> Path:
        p = Path(dst)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(self.stream)
        return p


def parse_multipart(content_type: str, body: bytes) -> tuple[dict[str, str], dict[str, FileStorage]]:
    """Parses RFC 7578 multipart/form-data into (form_fields, uploaded_files)."""
    form: dict[str, str] = {}
    files: dict[str, FileStorage] = {}
    m = re.search(r'boundary=([^;\s]+)', content_type)
    if not m or not body:
        return form, files
    boundary = m.group(1).strip('"').encode("latin1")
    delim = b"--" + boundary
    for part in body.split(delim)[1:]:
        if part.startswith(b"--"):
            break
        part = part.lstrip(b"\r\n")
        if b"\r\n\r\n" in part:
            raw_hdr, payload = part.split(b"\r\n\r\n", 1)
        elif b"\n\n" in part:
            raw_hdr, payload = part.split(b"\n\n", 1)
        else:
            continue
        if payload.endswith(b"\r\n"):
            payload = payload[:-2]
        elif payload.endswith(b"\n"):
            payload = payload[:-1]
        hdr_text = raw_hdr.decode("latin1", errors="replace")
        nm = re.search(r'name="([^"]+)"', hdr_text)
        if not nm:
            continue
        field_name = nm.group(1)
        fn = re.search(r'filename="([^"]*)"', hdr_text)
        if fn and fn.group(1):
            ct = re.search(r"Content-Type:\s*([^\r\n]+)", hdr_text, re.I)
            ctype = ct.group(1).strip() if ct else "application/octet-stream"
            files[field_name] = FileStorage(filename=secure_filename(fn.group(1)), content_type=ctype, stream=payload)
        else:
            form[field_name] = payload.decode("utf-8", errors="replace")
    return form, files
