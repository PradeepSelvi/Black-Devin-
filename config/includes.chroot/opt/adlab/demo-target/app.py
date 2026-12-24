"""Self-contained Plane 2 Demo Target App for Black Devin air-gapped QA & SAST labs.

Bound strictly inside the internal 10.99.0.0/24 Podman network (`adlab-net`).
Contains intentional static-analysis & security-header findings for defensive
training with Semgrep, Bandit, Gitleaks, Trivy, and packet capture inspection.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Any

from flask import Flask, jsonify, request

app = Flask(__name__)


def _init_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT, category TEXT)")
    conn.executemany(
        "INSERT INTO items (name, category) VALUES (?, ?)",
        [
            ("black-devin-core", "os"),
            ("adlab-monitor", "observability"),
            ("ghidra-workspace", "re"),
            ("android-emulator-profile", "mobile"),
        ],
    )
    conn.commit()
    return conn


DB = _init_db()


@app.route("/")
def index() -> tuple[str, int]:
    # Intentionally omits hardening headers (CSP, X-Frame-Options, X-Content-Type-Options)
    return (
        "<h1>Black Devin Air-Gapped Demo Target</h1>"
        "<p>Endpoints: <code>/search?q=core</code> and <code>/debug</code></p>",
        200,
    )


@app.route("/search")
def search() -> Any:
    query = request.args.get("q", "")
    # Intentional unsafe query construction for SAST (Bandit B608 / Semgrep) demonstration
    sql = f"SELECT id, name, category FROM items WHERE name LIKE '%{query}%'"  # nosec B608
    try:
        rows = DB.execute(sql).fetchall()
    except sqlite3.Error as exc:
        return jsonify({"error": str(exc), "query": query}), 400
    return jsonify({"results": [{"id": r[0], "name": r[1], "category": r[2]} for r in rows]})


@app.route("/debug")
def debug_info() -> Any:
    # Intentional exposed debug/diagnostics endpoint for header & config review labs
    return jsonify(
        {
            "service": "adlab-demo-target",
            "plane": "plane-2-isolated",
            "debug": True,
            "pid": os.getpid(),
            "python_env": os.environ.get("FLASK_ENV", "development"),
        }
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
