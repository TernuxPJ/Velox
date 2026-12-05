"""Shared VexoStream-inspired Obsidian Glass Design System & Bundled Font CSS for Velox."""
from __future__ import annotations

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

:root {
  --vx-bg: #030509;
  --vx-surf: rgba(12, 18, 31, 0.86);
  --vx-surf-solid: #0B111E;
  --vx-surf-hi: #131E33;
  --vx-line: rgba(38, 53, 80, 0.78);
  --vx-line-hi: rgba(59, 130, 246, 0.55);
  --vx-blue: #2563EB;
  --vx-blue-hi: #3B82F6;
  --vx-cyan: #38BDF8;
  --vx-green: #22C55E;
  --vx-red: #EF4444;
  --vx-text: #F8FAFC;
  --vx-muted: #9BB0CE;
  --vx-faint: #687D9E;
  --vx-sans: 'Geist', 'Vazirmatn', system-ui, -apple-system, sans-serif;
  --vx-mono: 'Geist Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  background:
    radial-gradient(880px 440px at 14% -8%, rgba(37, 99, 235, 0.16), transparent 60%),
    radial-gradient(640px 380px at 88% 0%, rgba(56, 189, 248, 0.09), transparent 55%),
    var(--vx-bg);
  color: var(--vx-text);
  font-family: var(--vx-sans);
  line-height: 1.58;
  min-height: 100vh;
  -webkit-font-smoothing: antialiased;
}
a { color: var(--vx-cyan); text-decoration: none; }
code, pre, .mono { font-family: var(--vx-mono); }
.vx-topbar {
  position: sticky; top: 0; z-index: 40;
  background: rgba(3, 5, 9, 0.84);
  backdrop-filter: blur(18px);
  border-bottom: 1px solid var(--vx-line);
}
.vx-topbar-in {
  max-width: 1180px; margin: 0 auto; padding: 13px 20px;
  display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
}
.vx-brand { display: inline-flex; align-items: center; gap: 10px; font-weight: 700; font-size: 17px; letter-spacing: -0.02em; color: #fff; }
.vx-brand-mark {
  width: 30px; height: 30px; border-radius: 9px; display: inline-flex; align-items: center; justify-content: center;
  background: linear-gradient(135deg, #2563EB, #38BDF8); color: #fff; font-weight: 800; font-size: 15px;
  box-shadow: 0 6px 18px rgba(37, 99, 235, 0.35);
}
.vx-pill {
  display: inline-flex; align-items: center; gap: 6px; padding: 6px 13px; border-radius: 99px;
  font-size: 12.5px; font-weight: 600; color: var(--vx-muted);
  background: var(--vx-surf); border: 1px solid var(--vx-line); transition: all .15s;
}
.vx-pill:hover, .vx-pill.active { color: #fff; border-color: var(--vx-line-hi); background: rgba(37, 99, 235, 0.2); }
.vx-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--vx-green); box-shadow: 0 0 8px var(--vx-green); }
.vx-wrap { max-width: 1180px; margin: 0 auto; padding: 26px 20px 84px; }
.vx-kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 12px; margin-bottom: 20px; }
.vx-kpi { background: var(--vx-surf); border: 1px solid var(--vx-line); border-radius: 16px; padding: 16px 18px; }
.vx-kpi .lbl { font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; color: var(--vx-faint); }
.vx-kpi .val { font-size: 24px; font-weight: 700; margin-top: 4px; color: var(--vx-cyan); letter-spacing: -0.02em; }
.vx-card { background: var(--vx-surf); border: 1px solid var(--vx-line); border-radius: 18px; padding: 20px 22px; margin-bottom: 16px; }
.vx-card h2 { font-size: 17px; font-weight: 700; letter-spacing: -0.015em; margin-bottom: 12px; }
.vx-input {
  background: #060A13; border: 1px solid var(--vx-line); color: var(--vx-text);
  padding: 9px 13px; border-radius: 11px; font-family: var(--vx-sans); font-size: 13.5px; outline: none;
}
.vx-input:focus { border-color: var(--vx-blue-hi); box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.22); }
.vx-btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 6px; cursor: pointer;
  background: linear-gradient(135deg, #2563EB, #1D4ED8); color: #fff; border: 1px solid #3B82F6;
  padding: 9px 16px; border-radius: 11px; font-family: var(--vx-sans); font-size: 13px; font-weight: 600;
}
.vx-btn:hover { filter: brightness(1.08); }
.vx-btn-del { background: rgba(239,68,68,0.14); border: 1px solid rgba(239,68,68,0.38); color: #FCA5A5; padding: 5px 10px; font-size: 12px; }
table.vx-table { width: 100%; border-collapse: collapse; font-size: 13.5px; }
table.vx-table th, table.vx-table td { text-align: start; padding: 11px 12px; border-bottom: 1px solid rgba(38,53,80,0.55); }
table.vx-table th { font-size: 11.5px; text-transform: uppercase; letter-spacing: 0.05em; color: var(--vx-faint); }
"""


def render_page(title: str, body_html: str, *, lang: str = "en", direction: str = "ltr", extra_css: str = "") -> str:
    return (
        f'<!doctype html><html lang="{lang}" dir="{direction}"><head>'
        f'<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{title}</title><style>{VELOX_THEME_CSS}{extra_css}</style></head>'
        f'<body>{body_html}</body></html>'
    )
