"""Static CSS/JS bundling, minification & content-hash fingerprinting (Flask-Assets parity)."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


def minify_css(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    text = re.sub(r"\s+", " ", text)
    return re.sub(r"\s*([{:;,}])\s*", r"\1", text).strip()


def minify_js(text: str) -> str:
    lines = [re.sub(r"(?<!:)//.*$", "", ln).strip() for ln in text.splitlines()]
    return " ".join(ln for ln in lines if ln)


@dataclass
class Bundle:
    files: list[str | Path]
    output: str
    kind: str = "css"
    minify: bool = True
    built_hash: str = field(default="", init=False)


class AssetManager:
    def __init__(self, app: Any = None, *, output_dir: str | Path = "static/dist"):
        self.output_dir = Path(output_dir)
        self.bundles: dict[str, Bundle] = {}
        if app is not None:
            app.extensions["assets"] = self

    def register(self, name: str, bundle: Bundle) -> Bundle:
        self.bundles[name] = bundle
        return bundle

    def build(self, name: str) -> Path:
        b = self.bundles[name]
        parts = [Path(f).read_text(encoding="utf-8") for f in b.files]
        merged = "\n".join(parts)
        if b.minify:
            merged = minify_css(merged) if b.kind == "css" else minify_js(merged)
        b.built_hash = hashlib.sha256(merged.encode("utf-8")).hexdigest()[:10]
        base = self.output_dir.resolve()
        base.mkdir(parents=True, exist_ok=True)
        out = (base / b.output.lstrip("/")).resolve()
        if not out.is_relative_to(base):
            raise PermissionError(f"Bundle output path traversal denied: {b.output!r}")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(merged, encoding="utf-8")
        return out
