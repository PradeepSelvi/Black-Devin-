"""Dark glass CSS theme for Black Devin Control Center (matches OOBE aesthetic)."""

CENTER_CSS = """
window.bd-center-window {
    background: linear-gradient(135deg, #070d19 0%, #0b1325 55%, #0f172a 100%);
    color: #e2e8f0;
}

window.bd-center-window headerbar {
    background-color: #080d1a;
    color: #e2e8f0;
    border-bottom: 1px solid rgba(56, 189, 248, 0.18);
    box-shadow: none;
}

window.bd-center-window headerbar button {
    background-color: rgba(15, 23, 42, 0.85);
    color: #cbd5e1;
    border: 1px solid rgba(56, 189, 248, 0.18);
    border-radius: 8px;
}

window.bd-center-window headerbar button:hover {
    background-color: rgba(56, 189, 248, 0.14);
    color: #f8fafc;
}

window.bd-center-window headerbar button:checked {
    background-color: rgba(56, 189, 248, 0.22);
    border-color: rgba(56, 189, 248, 0.55);
    color: #f8fafc;
}

.bd-card {
    background-color: rgba(15, 23, 42, 0.86);
    border: 1px solid rgba(56, 189, 248, 0.20);
    border-radius: 14px;
    padding: 16px;
}

.bd-title {
    font-size: 18px;
    font-weight: 700;
    color: #f8fafc;
}

.bd-muted {
    color: #94a3b8;
    font-size: 12px;
}

.bd-card button {
    background-color: rgba(30, 41, 59, 0.90);
    color: #e2e8f0;
    border: 1px solid rgba(56, 189, 248, 0.24);
    border-radius: 8px;
    padding: 6px 12px;
    font-weight: 600;
}

.bd-card button:hover {
    background-color: rgba(56, 189, 248, 0.18);
    border-color: rgba(56, 189, 248, 0.50);
    color: #f8fafc;
}

.bd-card list.boxed-list {
    background-color: rgba(11, 17, 32, 0.90);
    border: 1px solid rgba(56, 189, 248, 0.18);
    border-radius: 12px;
    color: #e2e8f0;
}

.bd-card list.boxed-list > row {
    background-color: rgba(15, 23, 42, 0.90);
    color: #e2e8f0;
    border-bottom: 1px solid rgba(56, 189, 248, 0.10);
}

.bd-card list.boxed-list > row:last-child {
    border-bottom: none;
}

.bd-card list.boxed-list > row .title {
    color: #f1f5f9;
    font-weight: 600;
}

.bd-card list.boxed-list > row .subtitle {
    color: #94a3b8;
}

.bd-card progressbar trough {
    background-color: rgba(30, 41, 59, 0.85);
    border-radius: 999px;
    min-height: 8px;
}

.bd-card progressbar progress {
    background-color: #38bdf8;
    border-radius: 999px;
    min-height: 8px;
}

.bd-pill-daily {
    background: rgba(56, 189, 248, 0.18);
    border: 1px solid rgba(56, 189, 248, 0.55);
    color: #7dd3fc;
    border-radius: 999px;
    padding: 4px 12px;
    font-weight: 700;
}

.bd-pill-lab {
    background: rgba(245, 158, 11, 0.18);
    border: 1px solid rgba(245, 158, 11, 0.55);
    color: #fcd34d;
    border-radius: 999px;
    padding: 4px 12px;
    font-weight: 700;
}

.bd-pill-tor {
    background: rgba(192, 132, 252, 0.18);
    border: 1px solid rgba(192, 132, 252, 0.55);
    color: #d8b4fe;
    border-radius: 999px;
    padding: 4px 12px;
    font-weight: 700;
}

.bd-pill-airgap {
    background: rgba(239, 68, 68, 0.20);
    border: 1px solid rgba(239, 68, 68, 0.65);
    color: #fca5a5;
    border-radius: 999px;
    padding: 4px 12px;
    font-weight: 700;
}

.bd-warn {
    color: #f87171;
    font-weight: 700;
}
"""
