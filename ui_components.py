"""MediSync AI UI layer: theme CSS, navbar, home page, chat header + empty state."""

from urllib.parse import quote

import streamlit as st

PAGES = ("Home", "Chatbot", "Report")

# --------------------------------------------------------------------------------------
# Icons (Lucide-style paths) drawn with CSS masks, so they follow `color` and are not
# touched by Streamlit's HTML sanitizer (they live in the stylesheet, not the markup).
# --------------------------------------------------------------------------------------
_ICON_PATHS = {
    "activity": '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "database": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14a9 3 0 0 0 18 0V5"/><path d="M3 12a9 3 0 0 0 18 0"/>',
    "check": '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><path d="m22 4-10 10.01-3-3"/>',
    "globe": '<circle cx="12" cy="12" r="10"/><path d="M2 12h20"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>',
    "calc": '<rect x="4" y="2" width="16" height="20" rx="2"/><path d="M8 6h8"/><path d="M8 10h.01M12 10h.01M16 10h.01M8 14h.01M12 14h.01M16 14h.01M8 18h.01M12 18h.01M16 18h.01"/>',
    "file": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M16 13H8"/><path d="M16 17H8"/><path d="M10 9H8"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "alert": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3z"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
}


def _icon_css() -> str:
    rules = []
    for name, body in _ICON_PATHS.items():
        svg = (
            "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
            "stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>"
            + body.replace('"', "'")
            + "</svg>"
        )
        rules.append(f'.ms-i-{name}{{--m:url("data:image/svg+xml,{quote(svg)}");}}')
    return "\n".join(rules)


_ECG_SVG = (
    "<svg xmlns='http://www.w3.org/2000/svg' width='600' height='90' viewBox='0 0 600 90'>"
    "<path d='M0 45H120L135 45L150 20L165 70L180 45H260L272 45L285 8L300 82L315 45H420L432 45L445 28L458 62L470 45H600' "
    "fill='none' stroke='%232dd4bf' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'/></svg>"
)

BASE_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;600&display=swap');

:root {
    --ms-bg: #070d1a;
    --ms-panel: rgba(255, 255, 255, 0.04);
    --ms-border: rgba(148, 163, 184, 0.18);
    --ms-border-strong: rgba(148, 163, 184, 0.32);
    --ms-text: #e6edf7;
    --ms-muted: #93a4bd;
    --ms-teal: #2dd4bf;
    --ms-sky: #38bdf8;
    --ms-violet: #a78bfa;
    --ms-ok: #34d399;
    --ms-warn: #fbbf24;
    --ms-bad: #fb7185;
}

html, body, .stApp, .stMarkdown, .stButton button, [data-testid="stChatInput"] textarea,
[data-testid="stSidebar"], [data-testid="stMarkdownContainer"] {
    font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif;
}

.stApp {
    color: var(--ms-text);
    background:
        radial-gradient(1100px 560px at 88% -8%, rgba(45, 212, 191, 0.15), transparent 60%),
        radial-gradient(900px 520px at -8% 8%, rgba(56, 189, 248, 0.12), transparent 55%),
        radial-gradient(800px 500px at 50% 115%, rgba(167, 139, 250, 0.10), transparent 60%),
        linear-gradient(rgba(148, 163, 184, 0.045) 1px, transparent 1px) 0 0 / 56px 56px,
        linear-gradient(90deg, rgba(148, 163, 184, 0.045) 1px, transparent 1px) 0 0 / 56px 56px,
        var(--ms-bg);
    background-attachment: fixed;
}

html, body, [data-testid="stMain"], [data-testid="stAppViewContainer"] { scroll-behavior: smooth; }
[data-testid="stHeader"] { background: transparent; height: 2.75rem; }
.stAppDeployButton, footer { display: none !important; }

[data-testid="stMainBlockContainer"] {
    padding-top: 3.1rem;
    padding-bottom: 3rem;
    max-width: 1240px;
}

h1, h2, h3 { letter-spacing: -0.02em; }

::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-thumb { background: rgba(148, 163, 184, 0.25); border-radius: 8px; }
::-webkit-scrollbar-thumb:hover { background: rgba(148, 163, 184, 0.4); }

/* ---------- icons ---------- */
.ms-ico {
    display: inline-block; width: 20px; height: 20px; background: currentColor;
    -webkit-mask: var(--m) center / contain no-repeat; mask: var(--m) center / contain no-repeat;
    vertical-align: middle;
}
.ms-ico-wrap {
    width: 42px; height: 42px; border-radius: 12px; display: grid; place-items: center;
    color: #5eead4; border: 1px solid rgba(45, 212, 191, 0.35);
    background: linear-gradient(135deg, rgba(45, 212, 191, 0.22), rgba(56, 189, 248, 0.10));
}
__ICONS__

/* ---------- buttons ---------- */
button[data-testid="stBaseButton-primary"] {
    background: linear-gradient(135deg, #14b8a6, #0ea5e9);
    border: 0; border-radius: 12px; font-weight: 700;
    box-shadow: 0 8px 24px rgba(20, 184, 166, 0.30);
    transition: transform .18s ease, box-shadow .18s ease, filter .18s ease;
}
button[data-testid="stBaseButton-primary"] p { color: #04121c !important; font-weight: 700; }
button[data-testid="stBaseButton-primary"]:hover {
    transform: translateY(-1px); filter: brightness(1.06);
    box-shadow: 0 12px 30px rgba(20, 184, 166, 0.42);
}
button[data-testid="stBaseButton-secondary"] {
    background: var(--ms-panel); color: var(--ms-text);
    border: 1px solid var(--ms-border); border-radius: 12px;
    transition: border-color .18s ease, background .18s ease, transform .18s ease;
}
button[data-testid="stBaseButton-secondary"]:hover {
    border-color: rgba(45, 212, 191, 0.6); background: rgba(45, 212, 191, 0.07); transform: translateY(-1px);
}

/* ---------- navbar ---------- */
.st-key-navbar {
    position: sticky; top: 2.75rem; z-index: 95;
    background: rgba(9, 16, 32, 0.72);
    backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
    border: 1px solid var(--ms-border); border-radius: 18px;
    padding: 0.55rem 0.9rem; box-shadow: 0 10px 40px rgba(0, 0, 0, 0.35);
}
.ms-nav-anchor { display: none; }
.ms-brand { display: flex; align-items: center; gap: 12px; padding: 2px 0; }
.ms-brand-icon {
    width: 38px; height: 38px; border-radius: 11px; flex-shrink: 0; color: #04121c;
    display: inline-grid; place-items: center;
    background: linear-gradient(135deg, #2dd4bf, #38bdf8);
    box-shadow: 0 6px 18px rgba(45, 212, 191, 0.35);
}
.ms-brand-icon .ms-ico { width: 22px; height: 22px; }
.ms-brand-title { font-weight: 800; font-size: 1.08rem; line-height: 1.1; letter-spacing: -0.02em; }
.ms-brand-sub { font-size: 0.72rem; color: var(--ms-muted); line-height: 1.2; margin-top: 2px; }

/* ---------- hero ---------- */
.ms-hero {
    position: relative; overflow: hidden; border-radius: 28px; margin: 1rem 0 1.2rem 0;
    padding: 3rem 2.6rem 5.6rem 2.6rem;
    border: 1px solid var(--ms-border-strong);
    background:
        linear-gradient(135deg, rgba(13, 148, 136, 0.34) 0%, rgba(11, 20, 40, 0.88) 52%, rgba(91, 33, 182, 0.30) 100%);
    box-shadow: 0 34px 90px rgba(0, 0, 0, 0.5), inset 0 1px 0 rgba(255, 255, 255, 0.07);
}
.ms-hero::before {
    content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 90px; opacity: 0.30; pointer-events: none;
    background: url("data:image/svg+xml,__ECG__") repeat-x 0 0 / 600px 90px;
    -webkit-mask-image: linear-gradient(90deg, transparent, #000 15%, #000 85%, transparent);
    mask-image: linear-gradient(90deg, transparent, #000 15%, #000 85%, transparent);
    animation: ms-ecg 10s linear infinite;
}
.ms-hero-grid { position: relative; display: grid; grid-template-columns: 1.1fr 0.9fr; gap: 2.4rem; align-items: center; }
.ms-hero-badge {
    display: inline-flex; align-items: center; gap: 8px; padding: 6px 13px; border-radius: 999px;
    background: rgba(45, 212, 191, 0.10); border: 1px solid rgba(45, 212, 191, 0.35);
    font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; font-weight: 600;
    letter-spacing: 0.06em; color: #99f6e4; margin-bottom: 1.1rem;
}
.ms-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--ms-teal); box-shadow: 0 0 0 0 rgba(45, 212, 191, 0.7); animation: ms-pulse 2s infinite; }
.ms-hero h1 {
    margin: 0 0 0.9rem 0; padding: 0; font-size: clamp(2.1rem, 4.2vw, 3.5rem); line-height: 1.06;
    font-weight: 800; letter-spacing: -0.035em; color: #fff;
}
.ms-grad {
    background: linear-gradient(90deg, #5eead4, #38bdf8 55%, #c4b5fd); -webkit-background-clip: text;
    background-clip: text; -webkit-text-fill-color: transparent; color: transparent;
}
.ms-hero p { margin: 0 0 1.2rem 0; max-width: 560px; font-size: 1.04rem; line-height: 1.65; color: rgba(226, 232, 240, 0.82); }
.ms-jump-row { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 0.4rem; }
.ms-jump-link {
    display: inline-block; padding: 6px 14px; border-radius: 999px; background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.16); color: #e2e8f0 !important; text-decoration: none !important;
    font-size: 0.82rem; font-weight: 500; transition: background .2s ease, transform .2s ease;
}
.ms-jump-link:hover { background: rgba(255, 255, 255, 0.14); transform: translateY(-1px); }

/* hero mock chat */
.ms-mock {
    border-radius: 20px; border: 1px solid var(--ms-border-strong); padding: 0 0 14px 0;
    background: rgba(8, 14, 28, 0.78); box-shadow: 0 24px 60px rgba(0, 0, 0, 0.5);
    backdrop-filter: blur(10px); transform: rotate(1.2deg); animation: ms-float 7s ease-in-out infinite;
}
.ms-mock-bar { display: flex; align-items: center; gap: 6px; padding: 11px 14px; border-bottom: 1px solid var(--ms-border); }
.ms-mock-bar i { width: 10px; height: 10px; border-radius: 50%; background: #475569; display: inline-block; }
.ms-mock-bar i:nth-child(1) { background: #fb7185; } .ms-mock-bar i:nth-child(2) { background: #fbbf24; } .ms-mock-bar i:nth-child(3) { background: #34d399; }
.ms-mock-bar em { margin-left: 8px; font-style: normal; font-size: 0.72rem; color: var(--ms-muted); font-family: 'JetBrains Mono', monospace; }
.ms-bubble { margin: 12px 14px 0 14px; padding: 10px 13px; border-radius: 14px; font-size: 0.86rem; line-height: 1.5; }
.ms-b-user { margin-left: 44px; background: rgba(45, 212, 191, 0.14); border: 1px solid rgba(45, 212, 191, 0.32); }
.ms-b-ai { margin-right: 24px; background: rgba(255, 255, 255, 0.05); border: 1px solid var(--ms-border); }
.ms-b-ai b { color: #99f6e4; }
.ms-chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 9px; }
.ms-chip {
    display: inline-flex; align-items: center; gap: 5px; padding: 3px 9px; border-radius: 999px;
    font-family: 'JetBrains Mono', monospace; font-size: 0.68rem; font-weight: 600;
    background: rgba(148, 163, 184, 0.10); border: 1px solid var(--ms-border); color: #cbd5e1;
}
.ms-chip-ok { background: rgba(52, 211, 153, 0.12); border-color: rgba(52, 211, 153, 0.4); color: #6ee7b7; }
.ms-chip-warn { background: rgba(251, 191, 36, 0.12); border-color: rgba(251, 191, 36, 0.4); color: #fcd34d; }
.ms-chip-teal { background: rgba(45, 212, 191, 0.12); border-color: rgba(45, 212, 191, 0.4); color: #5eead4; }
.ms-mock-note { text-align: center; font-size: 0.68rem; color: var(--ms-muted); margin-top: 11px; }

/* stats */
.ms-stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin: 0 0 0.4rem 0; }
.ms-stat { border: 1px solid var(--ms-border); background: var(--ms-panel); border-radius: 18px; padding: 1.05rem 1.2rem; }
.ms-stat b { display: block; font-size: 1.9rem; font-weight: 800; letter-spacing: -0.03em; line-height: 1.1; }
.ms-stat span { font-size: 0.8rem; color: var(--ms-muted); }

/* sections */
.ms-section-head { margin: 2.6rem 0 1rem 0; scroll-margin-top: 6.5rem; }
.ms-eyebrow { font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; letter-spacing: 0.1em; text-transform: uppercase; color: var(--ms-teal); font-weight: 600; margin-bottom: 0.3rem; }
.ms-section-head h2 { margin: 0 0 0.3rem 0; padding: 0; font-size: 1.7rem; font-weight: 800; letter-spacing: -0.03em; }
.ms-section-head p { margin: 0; color: var(--ms-muted); font-size: 0.95rem; }

/* cards */
.ms-grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }
.ms-card {
    position: relative; border: 1px solid var(--ms-border); background: var(--ms-panel); border-radius: 20px;
    padding: 1.35rem 1.4rem; height: 100%; transition: transform .22s ease, border-color .22s ease, box-shadow .22s ease;
}
.ms-card:hover { transform: translateY(-4px); border-color: rgba(45, 212, 191, 0.55); box-shadow: 0 18px 40px rgba(0, 0, 0, 0.35), 0 0 0 1px rgba(45, 212, 191, 0.12); }
.ms-card-kicker { font-family: 'JetBrains Mono', monospace; font-size: 0.68rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--ms-teal); font-weight: 600; margin: 0.9rem 0 0.35rem 0; }
.ms-card h3 { margin: 0 0 0.45rem 0; padding: 0; font-size: 1.1rem; font-weight: 700; }
.ms-card p { margin: 0; font-size: 0.9rem; line-height: 1.6; color: var(--ms-muted); }

/* pipeline */
.ms-flow { display: grid; grid-template-columns: repeat(5, 1fr); gap: 16px; }
.ms-node {
    position: relative; border: 1px solid var(--ms-border); background: var(--ms-panel); border-radius: 18px; padding: 1.1rem 1rem 1.15rem 1rem;
}
.ms-node-num { position: absolute; top: 10px; right: 12px; font-family: 'JetBrains Mono', monospace; font-size: 0.7rem; color: var(--ms-muted); }
.ms-node h4 { margin: 0.8rem 0 0.25rem 0; padding: 0; font-size: 0.98rem; font-weight: 700; }
.ms-node p { margin: 0; font-size: 0.8rem; line-height: 1.5; color: var(--ms-muted); }
.ms-node:not(:last-child)::after {
    content: ""; position: absolute; top: 40px; right: -17px; width: 18px; height: 2px; z-index: 2;
    background: repeating-linear-gradient(90deg, #2dd4bf 0 5px, transparent 5px 9px); background-size: 18px 2px;
    animation: ms-dash 0.9s linear infinite;
}
.ms-fallback { margin-top: 12px; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; color: var(--ms-muted); font-size: 0.82rem; }

/* trust row */
.ms-trust { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; }
.ms-trust-item { display: flex; gap: 12px; align-items: flex-start; padding: 1rem 1.1rem; border-radius: 16px; border: 1px solid var(--ms-border); background: var(--ms-panel); }
.ms-trust-item b { display: block; font-size: 0.92rem; margin-bottom: 2px; }
.ms-trust-item span { font-size: 0.8rem; color: var(--ms-muted); line-height: 1.45; }
.ms-trust-item .ms-ico { color: var(--ms-teal); flex-shrink: 0; margin-top: 2px; }

.ms-disclaimer {
    display: flex; gap: 12px; align-items: flex-start; margin: 1.2rem 0 0.4rem 0; padding: 0.9rem 1.1rem; border-radius: 14px;
    background: rgba(251, 191, 36, 0.07); border: 1px solid rgba(251, 191, 36, 0.28); color: #fde68a; font-size: 0.84rem; line-height: 1.55;
}
.ms-disclaimer .ms-ico { color: var(--ms-warn); flex-shrink: 0; margin-top: 1px; }

/* legacy classes (medisync_ui.py report studio) */
.ms-step { border-left: 3px solid var(--ms-teal); background: var(--ms-panel); border-radius: 0 14px 14px 0; padding: 0.9rem 1.05rem; margin-bottom: 0.75rem; }
.ms-step strong { display: block; margin-bottom: 0.2rem; }
.ms-step span { font-size: 0.88rem; color: var(--ms-muted); }
.ms-pill-row { display: flex; flex-wrap: wrap; gap: 8px; margin: 0.6rem 0 1.2rem 0; }
.ms-pill { padding: 5px 12px; border-radius: 999px; font-size: 0.8rem; font-weight: 600; border: 1px solid rgba(45, 212, 191, 0.35); background: rgba(45, 212, 191, 0.10); color: #99f6e4; }
.ms-report-banner {
    background: linear-gradient(135deg, rgba(13, 148, 136, 0.40), rgba(11, 20, 40, 0.9));
    border: 1px solid var(--ms-border-strong); color: #fff; border-radius: 20px; padding: 1.4rem 1.6rem; margin: 0.5rem 0 1.1rem 0;
}
.ms-report-banner h2 { margin: 0 0 0.25rem 0; padding: 0; color: #fff; font-size: 1.5rem; }
.ms-report-banner p { margin: 0; color: rgba(226, 232, 240, 0.86); font-size: 0.92rem; }
.ms-action-card { border: 1px solid var(--ms-border); background: var(--ms-panel); border-radius: 14px; padding: 0.85rem 1rem; margin-bottom: 0.65rem; }
.ms-action-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 0.35rem; }
.ms-badge { display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; }
.ms-action-title { font-weight: 700; font-size: 0.98rem; }
.ms-action-meta { font-size: 0.86rem; opacity: 0.86; margin-top: 0.2rem; }
.ms-action-quote { font-size: 0.8rem; opacity: 0.68; font-style: italic; margin-top: 0.35rem; }

/* ---------- report studio ---------- */
.ms-stepper { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin: 0 0 1rem 0; }
.ms-stp {
    display: flex; align-items: center; gap: 10px; padding: 0.7rem 0.9rem; border-radius: 14px; font-size: 0.86rem;
    border: 1px solid var(--ms-border); background: var(--ms-panel); color: var(--ms-muted);
}
.ms-stp b {
    width: 26px; height: 26px; border-radius: 50%; display: grid; place-items: center; flex-shrink: 0;
    font-family: 'JetBrains Mono', monospace; font-size: 0.76rem; border: 1px solid var(--ms-border-strong);
}
.ms-stp.done { color: #99f6e4; border-color: rgba(45, 212, 191, 0.35); }
.ms-stp.done b { background: rgba(45, 212, 191, 0.18); border-color: rgba(45, 212, 191, 0.5); }
.ms-stp.now {
    color: #fff; border-color: rgba(45, 212, 191, 0.7); box-shadow: 0 0 0 3px rgba(45, 212, 191, 0.10);
    background: linear-gradient(135deg, rgba(45, 212, 191, 0.16), rgba(56, 189, 248, 0.08));
}
.ms-stp.now b { background: linear-gradient(135deg, #2dd4bf, #38bdf8); color: #04121c; border: 0; font-weight: 700; }

.ms-kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 0.4rem 0 0.7rem 0; }
.ms-kpi { border: 1px solid var(--ms-border); background: var(--ms-panel); border-radius: 16px; padding: 0.9rem 1.1rem; }
.ms-kpi b { display: block; font-size: 1.75rem; font-weight: 800; letter-spacing: -0.03em; line-height: 1.1; }
.ms-kpi span { font-size: 0.78rem; color: var(--ms-muted); }
.ms-kpi.good b { color: #6ee7b7; } .ms-kpi.warn b { color: #fcd34d; } .ms-kpi.bad b { color: #fda4af; }
.ms-bar { height: 8px; border-radius: 99px; background: rgba(148, 163, 184, 0.18); overflow: hidden; margin: 0 0 1rem 0; }
.ms-bar i { display: block; height: 100%; border-radius: 99px; background: linear-gradient(90deg, #2dd4bf, #38bdf8); }
.ms-action-card { transition: border-color .2s ease, transform .2s ease; }
.ms-action-card:hover { border-color: var(--ms-border-strong); }
.ms-action-card.flag { border-color: rgba(251, 191, 36, 0.45); background: rgba(251, 191, 36, 0.05); }
.ms-badge-flag { color: #fcd34d; border: 1px solid rgba(251, 191, 36, 0.5); }
.ms-privacy { font-size: 0.78rem; color: var(--ms-muted); margin: 0.2rem 0 0.8rem 0; }
@media (max-width: 980px) { .ms-stepper, .ms-kpis { grid-template-columns: repeat(2, 1fr); } }

/* ---------- chat page ---------- */
.ms-chat-head {
    display: flex; justify-content: space-between; align-items: center; gap: 16px; flex-wrap: wrap;
    padding: 1.1rem 1.3rem; margin: 0.8rem 0 1rem 0; border-radius: 20px; border: 1px solid var(--ms-border);
    background: linear-gradient(135deg, rgba(13, 148, 136, 0.18), rgba(11, 20, 40, 0.55));
}
.ms-chat-head h2 { margin: 0; padding: 0; font-size: 1.35rem; font-weight: 800; letter-spacing: -0.03em; }
.ms-chat-head p { margin: 2px 0 0 0; font-size: 0.85rem; color: var(--ms-muted); }
.ms-empty { text-align: center; padding: 1.6rem 0 0.6rem 0; }
.ms-empty .ms-ico-wrap { width: 58px; height: 58px; border-radius: 18px; margin: 0 auto 0.9rem auto; }
.ms-empty .ms-ico-wrap .ms-ico { width: 28px; height: 28px; }
.ms-empty h2 { margin: 0 0 0.3rem 0; padding: 0; font-size: 1.8rem; font-weight: 800; letter-spacing: -0.03em; }
.ms-empty p { margin: 0 auto 1.2rem auto; max-width: 520px; color: var(--ms-muted); font-size: 0.95rem; }

.st-key-suggestions button, .st-key-home_prompts button {
    height: auto; min-height: 66px; padding: 0.85rem 1.1rem; border-radius: 16px; justify-content: flex-start; text-align: left;
}
.st-key-suggestions button > div, .st-key-home_prompts button > div { justify-content: flex-start; }
.st-key-suggestions button p, .st-key-home_prompts button p { text-align: left; font-size: 0.92rem; line-height: 1.4; }

[data-testid="stChatMessage"] {
    background: var(--ms-panel); border: 1px solid var(--ms-border); border-radius: 18px;
    padding: 1rem 1.2rem; margin-bottom: 0.85rem;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    background: linear-gradient(135deg, rgba(45, 212, 191, 0.12), rgba(56, 189, 248, 0.05));
    border-color: rgba(45, 212, 191, 0.30);
}
[data-testid="stBottom"] > div { background: transparent; }
[data-testid="stChatInput"] {
    border-radius: 18px; border: 1px solid var(--ms-border-strong); background: rgba(12, 20, 38, 0.92);
    box-shadow: 0 10px 40px rgba(0, 0, 0, 0.35); transition: border-color .2s ease, box-shadow .2s ease;
}
[data-testid="stChatInput"]:focus-within { border-color: var(--ms-teal); box-shadow: 0 0 0 3px rgba(45, 212, 191, 0.18), 0 10px 40px rgba(0, 0, 0, 0.35); }

.stMarkdown table { width: 100%; border-collapse: separate; border-spacing: 0; border: 1px solid var(--ms-border); border-radius: 12px; overflow: hidden; margin: 0.5rem 0 0.9rem 0; }
.stMarkdown th { background: rgba(45, 212, 191, 0.13); text-align: left; font-weight: 700; }
.stMarkdown th, .stMarkdown td { padding: 0.55rem 0.8rem; border-bottom: 1px solid var(--ms-border); border-right: 0; }
.stMarkdown tr:last-child td { border-bottom: 0; }

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] { background: linear-gradient(180deg, #0a1326 0%, #0b1730 100%); border-right: 1px solid var(--ms-border); }
.ms-side-brand { display: flex; align-items: center; gap: 11px; padding: 0.2rem 0 0.9rem 0; }
.ms-side-label { font-family: 'JetBrains Mono', monospace; font-size: 0.68rem; letter-spacing: 0.1em; text-transform: uppercase; color: var(--ms-muted); margin: 1.1rem 0 0.4rem 0; }
.ms-side-chip { margin-top: 8px; }
[data-testid="stFileUploaderDropzone"] { background: rgba(45, 212, 191, 0.05); border: 1.5px dashed rgba(45, 212, 191, 0.4); border-radius: 14px; }
.st-key-convos button { background: transparent; border: 1px solid transparent; justify-content: flex-start; text-align: left; }
.st-key-convos button:hover { background: rgba(45, 212, 191, 0.08); border-color: var(--ms-border); transform: none; }
.st-key-convos button p { text-align: left; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 0.88rem; }

/* ---------- animation ---------- */
@keyframes ms-ecg { from { background-position: 0 0; } to { background-position: -600px 0; } }
@keyframes ms-dash { from { background-position: 0 0; } to { background-position: 18px 0; } }
@keyframes ms-float { 0%, 100% { transform: rotate(1.2deg) translateY(0); } 50% { transform: rotate(1.2deg) translateY(-8px); } }
@keyframes ms-pulse { 0% { box-shadow: 0 0 0 0 rgba(45, 212, 191, 0.65); } 70% { box-shadow: 0 0 0 9px rgba(45, 212, 191, 0); } 100% { box-shadow: 0 0 0 0 rgba(45, 212, 191, 0); } }
@media (prefers-reduced-motion: reduce) { .ms-hero::before, .ms-mock, .ms-dot, .ms-node::after { animation: none !important; } }

/* ---------- responsive ---------- */
@media (max-width: 980px) {
    .ms-hero-grid, .ms-grid-3, .ms-trust { grid-template-columns: 1fr; }
    .ms-stats { grid-template-columns: repeat(2, 1fr); }
    .ms-flow { grid-template-columns: 1fr; }
    .ms-node:not(:last-child)::after { display: none; }
    .ms-hero { padding: 2rem 1.4rem 2.6rem 1.4rem; }
    .ms-mock { transform: none; animation: none; }
}
</style>
"""

HIDE_SIDEBAR_CSS = """
<style>
section[data-testid="stSidebar"],
[data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"] {
    display: none !important;
}
</style>
"""

_CSS = BASE_CSS.replace("__ICONS__", _icon_css()).replace(
    "__ECG__", quote(_ECG_SVG, safe="%")
)

# Prompts used on the home page and the empty chat state.
SUGGESTED_PROMPTS = [
    ("🫀", "Explain LDL, HDL and triglycerides in simple words"),
    ("⚖️", "Calculate my BMI: 72 kg, 5 ft 8 in"),
    ("🥗", "Diet tips to help manage high blood pressure"),
    ("🩸", "What is a healthy HbA1c range?"),
    ("🏃", "Suggest a safe exercise routine for prediabetes"),
    ("📄", "Summarise my uploaded report"),
]


def _html(block: str) -> str:
    """Flatten HTML for st.markdown: no blank lines or indentation (markdown would turn them into code blocks)."""
    return "\n".join(line.strip() for line in block.splitlines() if line.strip())


def _ico(name: str) -> str:
    return f'<i class="ms-ico ms-i-{name}"></i>'


def _ico_wrap(name: str) -> str:
    return f'<div class="ms-ico-wrap">{_ico(name)}</div>'


# Public aliases for other modules (medisync_ui.py).
ico_wrap = _ico_wrap
flatten_html = _html


# --------------------------------------------------------------------------------------
# Navigation helpers
# --------------------------------------------------------------------------------------
def get_active_page() -> str:
    page = st.session_state.get("active_page", "Home")
    if page not in PAGES:
        page = "Home"
        st.session_state["active_page"] = page
    return page


def inject_global_css(hide_sidebar: bool = False) -> None:
    st.markdown(_CSS, unsafe_allow_html=True)
    if hide_sidebar:
        st.markdown(HIDE_SIDEBAR_CSS, unsafe_allow_html=True)


def navigate_to(page: str) -> None:
    if page in PAGES and st.session_state.get("active_page") != page:
        st.session_state["active_page"] = page
        st.rerun()


def _ask_in_chat(prompt: str) -> None:
    """Queue a prompt for the chat page (app.py starts a fresh chat and sends it)."""
    st.session_state["queued_prompt"] = prompt
    st.session_state["queued_new_chat"] = True
    st.session_state["active_page"] = "Chatbot"
    st.rerun()


def render_navbar() -> str:
    """Top navbar with Home, Chatbot, and Report navigation."""
    active_page = get_active_page()

    with st.container(key="navbar"):
        col_brand, col_home, col_chat, col_report = st.columns(
            [3.2, 1.0, 1.0, 1.0], vertical_alignment="center"
        )
        with col_brand:
            st.markdown(
                _html(f"""
                    <div class="ms-brand">
                    <span class="ms-brand-icon">{_ico("activity")}</span>
                    <div>
                    <div class="ms-brand-title">MediSync AI</div>
                    <div class="ms-brand-sub">Clinical RAG &amp; HITL Report Studio</div>
                    </div>
                    </div>
                    """),
                unsafe_allow_html=True,
            )
        for col, name in (
            (col_home, "Home"),
            (col_chat, "Chatbot"),
            (col_report, "Report"),
        ):
            with col:
                if st.button(
                    name,
                    key=f"nav_{name.lower()}",
                    type="primary" if active_page == name else "secondary",
                    use_container_width=True,
                ):
                    navigate_to(name)
    return active_page


# --------------------------------------------------------------------------------------
# Sidebar + chat page helpers
# --------------------------------------------------------------------------------------
def render_sidebar_brand() -> None:
    st.markdown(
        _html(f"""
            <div class="ms-side-brand">
            <span class="ms-brand-icon">{_ico("activity")}</span>
            <div>
            <div class="ms-brand-title">Health Assistant</div>
            <div class="ms-brand-sub">Evidence-graded clinical chat</div>
            </div>
            </div>
            """),
        unsafe_allow_html=True,
    )


def render_chat_header(report_names: list[str] | None = None) -> None:
    report_names = report_names or []
    if report_names:
        label = (
            report_names[0]
            if len(report_names) == 1
            else f"{len(report_names)} reports"
        )
        report_chip = (
            f'<span class="ms-chip ms-chip-ok">report loaded · {label[:28]}</span>'
        )
    else:
        report_chip = '<span class="ms-chip">no report attached</span>'
    st.markdown(
        _html(f"""
            <div class="ms-chat-head">
            <div>
            <h2>AI Health Companion</h2>
            <p>Answers are checked against clinical guidelines before they reach you.</p>
            </div>
            <div class="ms-chips">
            <span class="ms-chip ms-chip-teal">guideline PDFs · FAISS</span>
            <span class="ms-chip ms-chip-teal">trusted web fallback</span>
            <span class="ms-chip ms-chip-teal">python calculators</span>
            {report_chip}
            </div>
            </div>
            """),
        unsafe_allow_html=True,
    )


def render_empty_state() -> None:
    """Welcome screen with clickable starter prompts. Clicking queues the prompt and reruns."""
    st.markdown(
        _html(f"""
            <div class="ms-empty">
            {_ico_wrap("activity")}
            <h2>How can I help with your health today?</h2>
            <p>Ask about lab values, nutrition or exercise. Upload a report in the sidebar for personalised answers.</p>
            </div>
            """),
        unsafe_allow_html=True,
    )
    with st.container(key="suggestions"):
        for row in range(0, len(SUGGESTED_PROMPTS), 2):
            cols = st.columns(2)
            for col, (emoji, text) in zip(cols, SUGGESTED_PROMPTS[row : row + 2]):
                with col:
                    if st.button(
                        f"{emoji}  {text}",
                        key=f"sugg_{row}_{text[:12]}",
                        use_container_width=True,
                    ):
                        st.session_state["queued_prompt"] = text
                        st.rerun()
    st.markdown(
        _html(f"""
            <div class="ms-disclaimer">{_ico("alert")}<div>
            MediSync is an informational assistant, not a doctor. It cannot diagnose or prescribe.
            For chest pain, breathing difficulty or stroke symptoms call your local emergency number (India: 112) immediately.
            </div></div>
            """),
        unsafe_allow_html=True,
    )


# --------------------------------------------------------------------------------------
# Home page
# --------------------------------------------------------------------------------------
def render_home_page() -> None:
    st.markdown(
        _html("""
            <div class="ms-hero"><div class="ms-hero-grid">
            <div>
            <div class="ms-hero-badge"><span class="ms-dot"></span>CLINICAL INTELLIGENCE AGENT · HITL VERIFIED</div>
            <h1>Clinical answers you can <span class="ms-grad">trace back to a source.</span></h1>
            <p>Ask guideline-backed health questions, get BMI and unit maths from real Python instead of guesses, and turn patient PDFs into structured, human-verified data.</p>
            <div class="ms-jump-row">
            <a class="ms-jump-link" href="#pipeline">How it works</a>
            <a class="ms-jump-link" href="#features">Features</a>
            <a class="ms-jump-link" href="#trust">Safety</a>
            </div>
            </div>
            <div>
            <div class="ms-mock">
            <div class="ms-mock-bar"><i></i><i></i><i></i><em>medisync · clinical chat</em></div>
            <div class="ms-bubble ms-b-user">My report shows high LDL. What should I focus on?</div>
            <div class="ms-bubble ms-b-ai"><b>According to your uploaded report,</b> LDL is flagged above the reference range. Guidelines emphasise diet quality, regular activity and a follow-up with your doctor.
            <div class="ms-chips">
            <span class="ms-chip ms-chip-ok">evidence: sufficient</span>
            <span class="ms-chip">PDF_1 · guideline</span>
            <span class="ms-chip">WEB_1 · who.int</span>
            </div></div>
            <div class="ms-mock-note">Illustrative example</div>
            </div>
            </div>
            </div></div>
            """),
        unsafe_allow_html=True,
    )

    # with st.container(key="hero_cta"):
    #     cta1, cta2, _ = st.columns([1.3, 1.3, 2.4])
    #     with cta1:
    #         if st.button(
    #             "Open Clinical Chatbot",
    #             type="primary",
    #             use_container_width=True,
    #             key="hero_go_chat",
    #         ):
    #             navigate_to("Chatbot")
    #     with cta2:
    #         if st.button(
    #             "Scan a Patient Report", use_container_width=True, key="hero_go_report"
    #         ):
    #             navigate_to("Report")

    # st.write("")
    # st.markdown(
    #     _html("""
    #         <div class="ms-stats">
    #         <div class="ms-stat"><b class="ms-grad">7</b><span>LangGraph nodes: rewrite, retrieve, grade, web, answer, tools</span></div>
    #         <div class="ms-stat"><b class="ms-grad">6</b><span>Trusted medical domains for web fallback (WHO, NHS, NIH, ICMR...)</span></div>
    #         <div class="ms-stat"><b class="ms-grad">2</b><span>Deterministic Python calculators: BMI and unit conversion</span></div>
    #         <div class="ms-stat"><b class="ms-grad">HITL</b><span>Every extracted report row is reviewed before export</span></div>
    #         </div>
    #         """),
    #     unsafe_allow_html=True,
    # )

    # ---- pipeline ----
    st.markdown(
        _html(f"""
            <div id="pipeline" class="ms-section-head">
            <div class="ms-eyebrow">Under the hood</div>
            <h2>Every answer goes through an evidence check</h2>
            <p>The assistant only answers from what it can show you: guideline PDFs first, trusted web sources second.</p>
            </div>
            <div class="ms-flow">
            <div class="ms-node"><span class="ms-node-num">01</span>{_ico_wrap("search")}<h4>Rewrite</h4><p>Turns your message into a clean standalone search query and strips identifiers.</p></div>
            <div class="ms-node"><span class="ms-node-num">02</span>{_ico_wrap("database")}<h4>Retrieve</h4><p>FAISS pulls the most relevant chunks from local guideline PDFs.</p></div>
            <div class="ms-node"><span class="ms-node-num">03</span>{_ico_wrap("check")}<h4>Grade</h4><p>A grader marks the evidence sufficient, partial or insufficient.</p></div>
            <div class="ms-node"><span class="ms-node-num">04</span>{_ico_wrap("globe")}<h4>Web fallback</h4><p>If guidelines fall short, Tavily searches only whitelisted medical sites.</p></div>
            <div class="ms-node"><span class="ms-node-num">05</span>{_ico_wrap("shield")}<h4>Answer</h4><p>Replies with citations, and refuses when nothing supports the claim.</p></div>
            </div>
            <div class="ms-fallback">{_ico("calc")} The answer step calls Python tools for BMI and unit maths, so numbers are computed, never guessed.</div>
            """),
        unsafe_allow_html=True,
    )

    # ---- features ----
    st.markdown(
        _html(f"""
            <div id="features" class="ms-section-head">
            <div class="ms-eyebrow">Capabilities</div>
            <h2>One workspace, two ways to work</h2>
            <p>Chat with guidelines, or structure a patient report for human review.</p>
            </div>
            <div class="ms-grid-3">
            <div class="ms-card">{_ico_wrap("activity")}<div class="ms-card-kicker">Chatbot</div><h3>Clinical RAG assistant</h3>
            <p>Retrieves guideline passages, grades their relevance, falls back to trusted web search when needed and keeps every thread saved in SQLite.</p></div>
            <div class="ms-card">{_ico_wrap("calc")}<div class="ms-card-kicker">Tool calling</div><h3>Accurate unit and BMI maths</h3>
            <p>Conversions and BMI run in bound Python functions through a LangGraph ToolNode, not LLM arithmetic. Ambiguous heights trigger a clarifying question.</p></div>
            <div class="ms-card">{_ico_wrap("file")}<div class="ms-card-kicker">Report studio</div><h3>Structured report extraction</h3>
            <p>Parses PDF and TXT reports into medications, labs, appointments and lifestyle actions with source quotes and confidence flags, in an editable grid.</p></div>
            </div>
            """),
        unsafe_allow_html=True,
    )

    # ---- try asking ----
    st.markdown(
        _html("""
            <div class="ms-section-head">
            <div class="ms-eyebrow">Try it</div>
            <h2>Start with a question</h2>
            <p>One click opens a new chat and sends it.</p>
            </div>
            """),
        unsafe_allow_html=True,
    )
    with st.container(key="home_prompts"):
        for row in range(0, 4, 2):
            cols = st.columns(2)
            for col, (emoji, text) in zip(cols, SUGGESTED_PROMPTS[row : row + 2]):
                with col:
                    if st.button(
                        f"{emoji}  {text}",
                        key=f"home_sugg_{row}_{text[:10]}",
                        use_container_width=True,
                    ):
                        _ask_in_chat(text)

    # ---- trust ----
    st.markdown(
        _html(f"""
            <div id="trust" class="ms-section-head">
            <div class="ms-eyebrow">Safety by design</div>
            <h2>Built to say "I don't know"</h2>
            <p>Health tools earn trust by their limits as much as their answers.</p>
            </div>
            <div class="ms-trust">
            <div class="ms-trust-item">{_ico("shield")}<div><b>Evidence-grounded</b><span>Medical facts come only from retrieved guidelines or whitelisted web sources.</span></div></div>
            <div class="ms-trust-item">{_ico("alert")}<div><b>Emergency first</b><span>Severe symptoms get an escalation message before anything else.</span></div></div>
            <div class="ms-trust-item">{_ico("calc")}<div><b>No guessed numbers</b><span>BMI and conversions are computed in code and range-checked.</span></div></div>
            <div class="ms-trust-item">{_ico("users")}<div><b>Human in the loop</b><span>Extracted report rows need your sign-off before export.</span></div></div>
            </div>
            <div class="ms-disclaimer">{_ico("alert")}<div>MediSync AI is an informational and document-structuring assistant built for educational and prototype use. It does not replace clinical assessment or professional medical judgment.</div></div>
            """),
        unsafe_allow_html=True,
    )

    st.divider()
    b1, b2, b3 = st.columns([2.2, 1.0, 1.0], vertical_alignment="center")
    with b1:
        st.markdown("**Ready to dive in?** Open either workspace.")
    with b2:
        if st.button("Go to Chatbot", key="foot_go_chat", use_container_width=True):
            navigate_to("Chatbot")
    with b3:
        if st.button(
            "Go to Report",
            type="primary",
            key="foot_go_report",
            use_container_width=True,
        ):
            navigate_to("Report")
