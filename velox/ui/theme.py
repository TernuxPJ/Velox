"""Velox Built-in UI — Exact Rubixo Site Design System (Zero Emoji, 100% Inline SVG + Local Geist/Vazirmatn)."""
from __future__ import annotations

import html as _html

SVG_ICONS: dict[str, str] = {
    "brand": '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 4l6.5 16L14 11h5L10.5 20"/><path d="M13 4l-2 6h5l-2.5 5"/></svg>',
    "db": '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 1.66 4.03 3 9 3s9-1.34 9-3V5"/><path d="M3 12c0 1.66 4.03 3 9 3s9-1.34 9-3"/></svg>',
    "code": '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>',
    "shield": '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>',
    "plus": '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>',
    "trash": '<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14H6L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/><path d="M9 6V4h6v2"/></svg>',
    "refresh": '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg>',
    "globe": '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>',
    "play": '<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polygon points="5 3 19 12 5 21 5 3"/></svg>',
    "layers": '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>',
    "cpu": '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/></svg>',
}


def icon(name: str) -> str:
    return SVG_ICONS.get(name, "")


VELOX_THEME_CSS = """
@font-face { font-family:'Geist'; src:url('/_velox/fonts/Geist-Regular.woff2') format('woff2'); font-weight:400; font-display:swap; }
@font-face { font-family:'Geist'; src:url('/_velox/fonts/Geist-Medium.woff2') format('woff2'); font-weight:500; font-display:swap; }
@font-face { font-family:'Geist'; src:url('/_velox/fonts/Geist-SemiBold.woff2') format('woff2'); font-weight:600; font-display:swap; }
@font-face { font-family:'Geist'; src:url('/_velox/fonts/Geist-Bold.woff2') format('woff2'); font-weight:700; font-display:swap; }
@font-face { font-family:'Geist Mono'; src:url('/_velox/fonts/GeistMono-Regular.woff2') format('woff2'); font-weight:400; font-display:swap; }
@font-face { font-family:'Geist Mono'; src:url('/_velox/fonts/GeistMono-Medium.woff2') format('woff2'); font-weight:500; font-display:swap; }
@font-face { font-family:'Geist Mono'; src:url('/_velox/fonts/GeistMono-SemiBold.woff2') format('woff2'); font-weight:600; font-display:swap; }
@font-face { font-family:'Vazirmatn'; src:url('/_velox/fonts/Vazirmatn-Regular.woff2') format('woff2'); font-weight:400; font-display:swap; }
@font-face { font-family:'Vazirmatn'; src:url('/_velox/fonts/Vazirmatn-Medium.woff2') format('woff2'); font-weight:500; font-display:swap; }
@font-face { font-family:'Vazirmatn'; src:url('/_velox/fonts/Vazirmatn-SemiBold.woff2') format('woff2'); font-weight:600; font-display:swap; }
@font-face { font-family:'Vazirmatn'; src:url('/_velox/fonts/Vazirmatn-Bold.woff2') format('woff2'); font-weight:700; font-display:swap; }

.vx-mark {
  width: 28px; height: 28px; border-radius: 8px; display: inline-flex; align-items: center; justify-content: center;
  background: linear-gradient(135deg, #2563EB, #38BDF8); color: #fff;
}
.vx-in {
  background: #070a10; border: 1px solid var(--border); color: var(--text);
  padding: 8px 12px; border-radius: 9px; font-family: var(--font-sans); font-size: 13px; outline: none;
}
.vx-in:focus { border-color: var(--blue); }
table.vx-tbl { width: 100%; border-collapse: collapse; font-size: 13px; }
table.vx-tbl th, table.vx-tbl td { text-align: start; padding: 10px 14px; border-bottom: 1px solid var(--border); }
table.vx-tbl th { color: var(--text-3); font-size: 11px; text-transform: uppercase; letter-spacing: 0.05em; font-family: var(--font-mono); }
.btn-danger { background: rgba(239,68,68,0.14); color: #fca5a5; border: 1px solid rgba(239,68,68,0.35); }
.btn-danger:hover { background: rgba(239,68,68,0.24); border-color: rgba(239,68,68,0.55); }
.m-badge { font-family: var(--font-mono); font-size: 11px; font-weight: 700; padding: 3px 9px; border-radius: 7px; text-transform: uppercase; }
.m-get { background: rgba(55,142,255,0.16); color: #60b0ff; }
.m-post { background: rgba(81,198,114,0.16); color: #51c672; }
.m-put, .m-patch { background: rgba(245,174,57,0.16); color: #f5ae39; }
.m-delete { background: rgba(239,68,68,0.16); color: #f87171; }
"""


def render_page(
    title: str,
    body_html: str,
    *,
    active_nav: str = "home",
    lang: str = "en",
    direction: str = "ltr",
    extra_css: str = "",
    include_highlight: bool = False,
) -> str:
    safe_title = _html.escape(str(title))
    safe_lang = _html.escape(str(lang), quote=True)
    safe_dir = "rtl" if direction == "rtl" else "ltr"
    hl_tag = '<script src="/_velox/js/highlight.js"></script>' if include_highlight else ""
    nav = f"""
  <div class="nav-wrap">
    <header class="nav-pill">
      <a class="brand" href="/">
        <span class="vx-mark">{icon("brand")}</span>
        <span>Velox</span>
        <span class="brand-tag">v2.0</span>
      </a>
      <nav class="nav-links" aria-label="Primary">
        <a href="/" class="{'active' if active_nav == 'home' else ''}">Overview</a>
        <a href="/admin" class="{'active' if active_nav == 'admin' else ''}">Admin</a>
        <a href="/docs" class="{'active' if active_nav == 'docs' else ''}">OpenAPI</a>
        <a href="/openapi.json">Schema</a>
      </nav>
      <div class="nav-actions">
        <a class="btn btn-secondary sm" href="/?lang={'en' if lang == 'fa' else 'fa'}">{icon("globe")}<span>{'EN' if lang == 'fa' else 'FA'}</span></a>
      </div>
    </header>
  </div>"""
    return (
        f'<!DOCTYPE html><html lang="{safe_lang}" dir="{safe_dir}"><head>'
        f'<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{safe_title}</title>'
        f'<link rel="icon" href="/favicon.ico">'
        f'<link rel="stylesheet" href="/_velox/css/tokens.css">'
        f'<link rel="stylesheet" href="/_velox/css/layout.css">'
        f'<link rel="stylesheet" href="/_velox/css/components.css">'
        f'<style>{VELOX_THEME_CSS}{extra_css}</style></head>'
        f'<body>{nav}<main>{body_html}</main>{hl_tag}</body></html>'
    )
