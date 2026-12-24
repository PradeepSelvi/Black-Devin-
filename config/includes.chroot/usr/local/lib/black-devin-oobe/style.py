"""Furious Glassmorphic GTK4/Libadwaita stylesheet for Black Devin OOBE."""

OOBE_CSS = """
window.bd-oobe-window {
    background-color: #0b1120;
    color: #e2e8f0;
    font-family: "Inter", "Noto Sans", sans-serif;
}

.bd-sidebar {
    background-color: #080d1a;
    border-right: 1px solid rgba(56, 189, 248, 0.20);
    padding: 20px 14px 16px 14px;
}

.bd-brand-title {
    font-size: 18px;
    font-weight: 800;
    color: #f8fafc;
    letter-spacing: 0.3px;
}

.bd-brand-sub {
    font-size: 11px;
    color: #94a3b8;
}

.bd-step-btn {
    background: transparent;
    border: 1px solid transparent;
    border-left: 3px solid transparent;
    border-radius: 10px;
    padding: 8px 10px;
    margin: 2px 0;
    color: #94a3b8;
    font-size: 13px;
    font-weight: 500;
    transition: all 150ms ease;
}

.bd-step-btn:hover {
    background-color: rgba(56, 189, 248, 0.08);
    color: #e2e8f0;
}

.bd-step-btn.active {
    background-color: rgba(56, 189, 248, 0.14);
    border: 1px solid rgba(56, 189, 248, 0.26);
    border-left: 3px solid #38bdf8;
    color: #f8fafc;
    font-weight: 600;
}

.bd-step-btn.done {
    color: #cbd5e1;
}

.bd-step-glyph {
    font-family: "JetBrains Mono", monospace;
    font-size: 12px;
    min-width: 18px;
}

.bd-step-glyph.active {
    color: #38bdf8;
}

.bd-step-glyph.done {
    color: #22c55e;
}

.bd-progress progress {
    background-color: #38bdf8;
    border-radius: 0;
    min-height: 3px;
}

.bd-progress trough {
    background-color: rgba(56, 189, 248, 0.10);
    border-radius: 0;
    min-height: 3px;
}

.bd-hero-title {
    font-size: 26px;
    font-weight: 800;
    color: #f8fafc;
    letter-spacing: -0.2px;
}

.bd-hero-sub {
    font-size: 14px;
    color: #94a3b8;
}

.bd-card {
    background-color: #0f172a;
    border: 1px solid rgba(56, 189, 248, 0.18);
    border-radius: 12px;
    padding: 16px;
}

.bd-card-highlight {
    background-color: rgba(14, 116, 144, 0.20);
    border: 1px solid rgba(56, 189, 248, 0.45);
    border-radius: 12px;
    padding: 16px;
}

.bd-card-title {
    font-size: 14px;
    font-weight: 700;
    color: #f1f5f9;
}

.bd-muted {
    font-size: 12px;
    color: #94a3b8;
}

.bd-mono {
    font-family: "JetBrains Mono", monospace;
    font-size: 12px;
    color: #cbd5e1;
}

.bd-badge-ok {
    background-color: rgba(34, 197, 94, 0.16);
    border: 1px solid rgba(34, 197, 94, 0.45);
    color: #4ade80;
    border-radius: 999px;
    padding: 2px 10px;
    font-size: 11px;
    font-weight: 700;
}

.bd-badge-warn {
    background-color: rgba(245, 158, 11, 0.16);
    border: 1px solid rgba(245, 158, 11, 0.45);
    color: #fbbf24;
    border-radius: 999px;
    padding: 2px 10px;
    font-size: 11px;
    font-weight: 700;
}

.bd-badge-info {
    background-color: rgba(56, 189, 248, 0.15);
    border: 1px solid rgba(56, 189, 248, 0.42);
    color: #38bdf8;
    border-radius: 999px;
    padding: 2px 10px;
    font-size: 11px;
    font-weight: 700;
}

.bd-nav-bar {
    background-color: #080d1a;
    border-top: 1px solid rgba(56, 189, 248, 0.16);
    padding: 12px 24px;
}

button.bd-primary-cta {
    background: #0ea5e9;
    color: #04111d;
    font-weight: 700;
    border-radius: 999px;
    padding: 8px 22px;
    border: none;
    transition: all 150ms ease;
}

button.bd-primary-cta:hover {
    background: #38bdf8;
}

button.bd-primary-cta:disabled {
    background: rgba(56, 189, 248, 0.30);
    color: rgba(248, 250, 252, 0.65);
}

button.bd-secondary-btn {
    background-color: rgba(30, 41, 59, 0.85);
    border: 1px solid rgba(56, 189, 248, 0.25);
    color: #e2e8f0;
    border-radius: 8px;
    padding: 6px 14px;
    font-weight: 600;
}

button.bd-secondary-btn:hover {
    background-color: rgba(56, 189, 248, 0.16);
    border-color: rgba(56, 189, 248, 0.45);
}

button.bd-ghost-btn {
    background: transparent;
    color: #94a3b8;
    border: none;
    padding: 6px 12px;
}

button.bd-ghost-btn:hover {
    color: #f8fafc;
}
"""
