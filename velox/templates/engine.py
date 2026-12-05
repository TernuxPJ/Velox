"""Self-contained Velox Template Engine (Jinja2 parity: {{ var|filter }}, {% if %}, {% for %}, {% extends %}/{% block %})."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Callable

from .markup import Markup, escape

_TOKEN_RE = re.compile(r"(\{\{.*?\}\}|\{%.*?%\}|\{#.*?#\})", re.DOTALL)
_EXTENDS_RE = re.compile(r"\{%\s*extends\s+[\"\']([^\"\']+)[\"\']\s*%\}")
_BLOCK_RE = re.compile(r'\{%\s*block\s+([A-Za-z_][A-Za-z0-9_]*)\s*%\}(.*?)\{%\s*endblock\s*%\}', re.DOTALL)


DEFAULT_FILTERS: dict[str, Callable[[Any], Any]] = {
    "upper": lambda v: str(v).upper(),
    "lower": lambda v: str(v).lower(),
    "title": lambda v: str(v).title(),
    "trim": lambda v: str(v).strip(),
    "length": len,
    "safe": lambda v: Markup(str(v)),
    "default": lambda v: v if v is not None else "",
}


def _resolve_expr(expr: str, ctx: dict[str, Any], filters: dict[str, Callable[[Any], Any]]) -> Any:
    parts = [p.strip() for p in expr.split("|")]
    base = parts[0]
    val: Any
    if (base.startswith('"') and base.endswith('"')) or (base.startswith("'") and base.endswith("'")):
        val = base[1:-1]
    elif base.isdigit():
        val = int(base)
    elif base in ("True", "true"):
        val = True
    elif base in ("False", "false"):
        val = False
    else:
        cur: Any = ctx
        for seg in base.split("."):
            if isinstance(cur, dict):
                cur = cur.get(seg, "")
            else:
                cur = getattr(cur, seg, "")
        val = cur
    for flt in parts[1:]:
        fn = filters.get(flt)
        if fn:
            val = fn(val)
    return val


def _eval_cond(cond: str, ctx: dict[str, Any], filters: dict[str, Callable[[Any], Any]]) -> bool:
    cond = cond.strip()
    if cond.startswith("not "):
        return not _eval_cond(cond[4:], ctx, filters)
    for op in ("==", "!=", ">=", "<=", ">", "<"):
        if op in cond:
            left, right = cond.split(op, 1)
            lv = _resolve_expr(left.strip(), ctx, filters)
            rv = _resolve_expr(right.strip(), ctx, filters)
            return {
                "==": lv == rv,
                "!=": lv != rv,
                ">=": lv >= rv,
                "<=": lv <= rv,
                ">": lv > rv,
                "<": lv < rv,
            }[op]
    return bool(_resolve_expr(cond, ctx, filters))


def _render_tokens(tokens: list[str], idx: int, ctx: dict[str, Any], filters: dict[str, Callable[[Any], Any]], stop_tags: set[str]) -> tuple[str, int, str]:
    out: list[str] = []
    n = len(tokens)
    while idx < n:
        tok = tokens[idx]
        idx += 1
        if tok.startswith("{#"):
            continue
        if tok.startswith("{{"):
            expr = tok[2:-2].strip()
            val = _resolve_expr(expr, ctx, filters)
            out.append(str(val) if isinstance(val, Markup) else str(escape(val)))
            continue
        if tok.startswith("{%"):
            tag = tok[2:-2].strip()
            keyword = tag.split(None, 1)[0] if tag else ""
            if keyword in stop_tags:
                return "".join(out), idx, tag
            if keyword == "if":
                cond = tag[2:].strip()
                true_body, idx, end_tag = _render_tokens(tokens, idx, ctx, filters, {"else", "endif"})
                false_body = ""
                if end_tag.startswith("else"):
                    false_body, idx, _ = _render_tokens(tokens, idx, ctx, filters, {"endif"})
                out.append(true_body if _eval_cond(cond, ctx, filters) else false_body)
            elif keyword == "for":
                m = re.match(r"for\s+([A-Za-z_][A-Za-z0-9_]*)\s+in\s+(.+)", tag)
                if m:
                    var_name, iter_expr = m.group(1), m.group(2).strip()
                    # Capture body tokens up to matching endfor
                    depth = 1
                    body_tokens: list[str] = []
                    while idx < n and depth > 0:
                        t = tokens[idx]
                        idx += 1
                        if t.startswith("{%"):
                            kw = t[2:-2].strip().split(None, 1)[0]
                            if kw == "for":
                                depth += 1
                            elif kw == "endfor":
                                depth -= 1
                                if depth == 0:
                                    break
                        body_tokens.append(t)
                    items = _resolve_expr(iter_expr, ctx, filters) or []
                    for item in items:
                        child_ctx = dict(ctx)
                        child_ctx[var_name] = item
                        chunk, _, _ = _render_tokens(body_tokens, 0, child_ctx, filters, set())
                        out.append(chunk)
            continue
        out.append(tok)
    return "".join(out), idx, ""


class TemplateEngine:
    """File & string template renderer with inheritance and auto-escaping."""

    def __init__(self, template_folder: str | Path | None = None):
        self.template_folder = Path(template_folder) if template_folder else None
        self.filters: dict[str, Callable[[Any], Any]] = dict(DEFAULT_FILTERS)

    def _expand_inheritance(self, source: str) -> str:
        m = _EXTENDS_RE.search(source)
        if not m or not self.template_folder:
            return source
        parent_name = m.group(1)
        parent_src = (self.template_folder / parent_name).read_text(encoding="utf-8")
        child_blocks = {bm.group(1): bm.group(2) for bm in _BLOCK_RE.finditer(source)}

        def repl(bm: re.Match[str]) -> str:
            bname = bm.group(1)
            return child_blocks.get(bname, bm.group(2))

        return _BLOCK_RE.sub(repl, parent_src)

    def render_string(self, source: str, **context: Any) -> str:
        expanded = self._expand_inheritance(source)
        tokens = _TOKEN_RE.split(expanded)
        rendered, _, _ = _render_tokens(tokens, 0, context, self.filters, set())
        return rendered

    def render(self, template_name: str, **context: Any) -> str:
        if not self.template_folder:
            raise FileNotFoundError("No template_folder configured on Velox app.")
        src = (self.template_folder / template_name).read_text(encoding="utf-8")
        return self.render_string(src, **context)


def render_template_string(source: str, **context: Any) -> str:
    return TemplateEngine().render_string(source, **context)
