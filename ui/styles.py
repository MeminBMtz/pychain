DARK_THEME_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=Syne:wght@400;600;700;800&display=swap');

:root {
    --bg-primary:    #0a0a0f;
    --bg-secondary:  #111118;
    --bg-card:       #16161f;
    --bg-hover:      #1e1e2a;
    --accent-green:  #00ff88;
    --accent-blue:   #4488ff;
    --accent-amber:  #ffaa00;
    --accent-red:    #ff4466;
    --text-primary:  #e8e8f0;
    --text-secondary:#8888aa;
    --text-muted:    #44445a;
    --border:        #2a2a3a;
    --border-accent: #00ff8830;
    --font-display:  'Syne', sans-serif;
    --font-mono:     'Space Mono', monospace;
}

/* ── Reset global ── */
html, body, [data-testid="stApp"] {
    background-color: var(--bg-primary) !important;
    color: var(--text-primary) !important;
    font-family: var(--font-display) !important;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background-color: var(--bg-secondary) !important;
    border-right: 1px solid var(--border) !important;
}
[data-testid="stSidebar"] * {
    color: var(--text-primary) !important;
    font-family: var(--font-display) !important;
}

/* ── Inputs ── */
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stSelectbox"] select {
    background-color: var(--bg-card) !important;
    border: 1px solid var(--border) !important;
    color: var(--text-primary) !important;
    border-radius: 6px !important;
    font-family: var(--font-display) !important;
}
[data-testid="stTextInput"] input:focus,
[data-testid="stNumberInput"] input:focus {
    border-color: var(--accent-green) !important;
    box-shadow: 0 0 0 2px var(--border-accent) !important;
}

/* ── Buttons ── */
[data-testid="stButton"] button {
    background: var(--bg-card) !important;
    color: var(--text-primary) !important;
    border: 1px solid var(--border) !important;
    border-radius: 6px !important;
    font-family: var(--font-display) !important;
    font-weight: 600 !important;
    letter-spacing: 0.03em !important;
    transition: all 0.18s ease !important;
}
[data-testid="stButton"] button:hover {
    border-color: var(--accent-green) !important;
    color: var(--accent-green) !important;
    box-shadow: 0 0 12px var(--border-accent) !important;
}
[data-testid="stButton"] button[kind="primary"] {
    background: linear-gradient(135deg, #00cc6a, #00ff88) !important;
    color: #0a0a0f !important;
    border: none !important;
    font-weight: 700 !important;
}
[data-testid="stButton"] button[kind="primary"]:hover {
    box-shadow: 0 0 24px #00ff8855 !important;
    color: #0a0a0f !important;
}

/* ── Metrics ── */
[data-testid="stMetric"] {
    background: var(--bg-card) !important;
    border: 1px solid var(--border) !important;
    border-radius: 10px !important;
    padding: 16px !important;
}
[data-testid="stMetricLabel"] {
    color: var(--text-secondary) !important;
    font-size: 11px !important;
    text-transform: uppercase !important;
    letter-spacing: 0.1em !important;
    font-family: var(--font-mono) !important;
}
[data-testid="stMetricValue"] {
    color: var(--text-primary) !important;
    font-family: var(--font-mono) !important;
    font-size: 28px !important;
}

/* ── Expanders ── */
[data-testid="stExpander"] {
    background: var(--bg-card) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    margin-bottom: 6px !important;
}
[data-testid="stExpander"]:hover {
    border-color: var(--border-accent) !important;
}

/* ── Tabs ── */
[data-testid="stTabs"] [data-baseweb="tab-list"] {
    background: var(--bg-secondary) !important;
    border-radius: 8px !important;
    padding: 4px !important;
    gap: 4px !important;
    border-bottom: none !important;
}
[data-testid="stTabs"] [data-baseweb="tab"] {
    background: transparent !important;
    color: var(--text-secondary) !important;
    border-radius: 6px !important;
    font-family: var(--font-display) !important;
    font-weight: 600 !important;
    font-size: 13px !important;
    border: none !important;
}
[data-testid="stTabs"] [aria-selected="true"] {
    background: var(--bg-card) !important;
    color: var(--accent-green) !important;
}

/* ── Alerts ── */
[data-testid="stSuccess"] {
    background: #00ff8810 !important;
    border: 1px solid #00ff8840 !important;
    border-radius: 8px !important;
    color: var(--accent-green) !important;
}
[data-testid="stError"] {
    background: #ff446610 !important;
    border: 1px solid #ff446640 !important;
    border-radius: 8px !important;
}
[data-testid="stWarning"] {
    background: #ffaa0010 !important;
    border: 1px solid #ffaa0040 !important;
    border-radius: 8px !important;
}
[data-testid="stInfo"] {
    background: #4488ff10 !important;
    border: 1px solid #4488ff40 !important;
    border-radius: 8px !important;
}

/* ── Code blocks ── */
[data-testid="stCode"] {
    background: var(--bg-secondary) !important;
    border: 1px solid var(--border) !important;
    border-radius: 6px !important;
    font-family: var(--font-mono) !important;
    font-size: 11px !important;
}

/* ── Divider ── */
hr {
    border-color: var(--border) !important;
    margin: 20px 0 !important;
}

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: var(--bg-primary); }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: var(--text-muted); }

/* ── Radio buttons ── */
[data-testid="stRadio"] label {
    color: var(--text-secondary) !important;
    font-family: var(--font-display) !important;
}
[data-testid="stRadio"] [aria-checked="true"] + div {
    color: var(--accent-green) !important;
}

/* ── Plotly charts background ── */
.js-plotly-plot .plotly {
    background: transparent !important;
}
</style>
"""


def card(title: str, value: str, subtitle: str = "", accent: str = "#00ff88") -> str:
    return f"""
    <div style="
        background: #16161f;
        border: 1px solid #2a2a3a;
        border-left: 3px solid {accent};
        border-radius: 10px;
        padding: 18px 20px;
        margin-bottom: 12px;
        font-family: 'Syne', sans-serif;
    ">
        <div style="
            color: #8888aa;
            font-size: 10px;
            text-transform: uppercase;
            letter-spacing: 0.12em;
            margin-bottom: 6px;
            font-family: 'Space Mono', monospace;
        ">{title}</div>
        <div style="
            color: #e8e8f0;
            font-size: 26px;
            font-weight: 700;
            line-height: 1;
            margin-bottom: 4px;
        ">{value}</div>
        <div style="
            color: #44445a;
            font-size: 11px;
            font-family: 'Space Mono', monospace;
        ">{subtitle}</div>
    </div>
    """


def hash_pill(h: str, length: int = 16) -> str:
    short = h[:length] + "..."
    return f"""
    <code style="
        background: #111118;
        border: 1px solid #2a2a3a;
        border-radius: 4px;
        padding: 3px 8px;
        font-family: 'Space Mono', monospace;
        font-size: 11px;
        color: #00ff88;
        letter-spacing: 0.04em;
    ">{short}</code>
    """


def section_header(title: str, subtitle: str = "", accent: str = "#00ff88") -> str:
    sub = f'<div style="color:#8888aa;font-size:12px;margin-top:4px;font-family:\'Space Mono\',monospace;">{subtitle}</div>' if subtitle else ""
    return f"""
    <div style="margin: 28px 0 16px 0;">
        <div style="
            display: flex;
            align-items: center;
            gap: 10px;
        ">
            <div style="
                width: 3px;
                height: 22px;
                background: {accent};
                border-radius: 2px;
                box-shadow: 0 0 8px {accent}88;
            "></div>
            <div style="
                font-family: 'Syne', sans-serif;
                font-size: 17px;
                font-weight: 700;
                color: #e8e8f0;
                letter-spacing: 0.02em;
            ">{title}</div>
        </div>
        {sub}
    </div>
    """


def status_badge(label: str, ok: bool) -> str:
    color = "#00ff88" if ok else "#ff4466"
    bg = "#00ff8812" if ok else "#ff446612"
    symbol = "●" if ok else "●"
    return f"""
    <span style="
        background: {bg};
        border: 1px solid {color}44;
        color: {color};
        border-radius: 20px;
        padding: 3px 10px;
        font-size: 11px;
        font-family: 'Space Mono', monospace;
        font-weight: 700;
        letter-spacing: 0.05em;
    ">{symbol} {label}</span>
    """


def tx_row(sender: str, recipient: str, amount: float, fee: float, tx_id: str) -> str:
    return f"""
    <div style="
        background: #16161f;
        border: 1px solid #2a2a3a;
        border-radius: 8px;
        padding: 14px 16px;
        margin-bottom: 8px;
        display: flex;
        align-items: center;
        gap: 12px;
        font-family: 'Space Mono', monospace;
    ">
        <div style="flex:1;">
            <div style="color:#8888aa;font-size:9px;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:3px;">TX ID</div>
            <div style="color:#4488ff;font-size:11px;">{tx_id[:20]}...</div>
        </div>
        <div style="flex:1;">
            <div style="color:#8888aa;font-size:9px;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:3px;">De → A</div>
            <div style="color:#e8e8f0;font-size:11px;">{sender[:10]}... → {recipient[:10]}...</div>
        </div>
        <div style="text-align:right;">
            <div style="color:#00ff88;font-size:16px;font-weight:700;">{amount} <span style="font-size:10px;color:#8888aa;">coins</span></div>
            <div style="color:#ffaa00;font-size:10px;">fee: {fee}</div>
        </div>
    </div>
    """