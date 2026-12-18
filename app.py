"""AutoVista Flask application: filtered vehicle analytics backed by SQLite."""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, render_template, request

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "database" / "cars.db"
QUERIES_PATH = BASE_DIR / "database" / "queries.sql"

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False


def connect_db() -> sqlite3.Connection:
    """Open the project database regardless of the process working directory."""
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def run_query(sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    con = connect_db()
    try:
        return [dict(row) for row in con.execute(sql, params).fetchall()]
    finally:
        con.close()


def load_queries() -> list[tuple[str, str]]:
    """Read named, read-only analysis queries from database/queries.sql."""
    if not QUERIES_PATH.exists():
        return []
    content = QUERIES_PATH.read_text(encoding="utf-8")
    parts = re.split(r"--\s*name:\s*(.*?)\s*\n", content)
    return [(parts[i].strip(), parts[i + 1].strip())
            for i in range(1, len(parts) - 1, 2)]


def build_filter() -> tuple[str, list[Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    for column in ("brand", "fuel", "transmission"):
        value = request.args.get(column, "").strip()
        if value:
            clauses.append(f"{column} = ?")
            params.append(value)
    search = request.args.get("q", "").strip()
    if search:
        clauses.append("name LIKE ?")
        params.append(f"%{search[:80]}%")
    max_budget = request.args.get("max_price", "").strip()
    if max_budget:
        try:
            budget = float(max_budget)
            if budget < 0 or budget > 10000:
                raise ValueError
            clauses.append("price_lakh <= ?")
            params.append(budget)
        except ValueError:
            # Invalid optional filters are ignored; the API still returns valid data.
            pass
    return (" WHERE " + " AND ".join(clauses)) if clauses else "", params


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/api/health")
def health():
    try:
        count = run_query("SELECT COUNT(*) AS n FROM cars")[0]["n"]
        return jsonify({"status": "ok", "database": "connected", "records": count})
    except (sqlite3.Error, FileNotFoundError) as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500


@app.get("/api/options")
def options():
    result: dict[str, list[str]] = {}
    for column in ("brand", "fuel", "transmission"):
        result[column] = [row[column] for row in run_query(
            f"SELECT DISTINCT {column} FROM cars WHERE {column} IS NOT NULL ORDER BY {column}")]
    return jsonify(result)


@app.get("/api/summary")
def summary():
    where, params = build_filter()
    row = run_query(
        f"SELECT COUNT(*) AS total, ROUND(AVG(price_lakh), 2) AS avg_price, "
        f"ROUND(AVG(km_driven)) AS avg_km, ROUND(AVG(car_age), 1) AS avg_age, "
        f"ROUND(MIN(price_lakh), 2) AS min_price, ROUND(MAX(price_lakh), 2) AS max_price "
        f"FROM cars{where}", tuple(params))[0]
    top = run_query(
        f"SELECT brand, COUNT(*) AS listings FROM cars{where} "
        f"GROUP BY brand ORDER BY listings DESC, brand LIMIT 1", tuple(params))
    row["top_brand"] = top[0]["brand"] if top else "—"
    return jsonify(row)


@app.get("/api/cars")
def cars():
    where, params = build_filter()
    try:
        limit = min(max(int(request.args.get("limit", "100")), 1), 250)
    except ValueError:
        limit = 100
    rows = run_query(
        f"SELECT name, year, price_lakh, km_driven, fuel, transmission, owner, brand "
        f"FROM cars{where} ORDER BY price_lakh DESC LIMIT ?", tuple(params + [limit]))
    return jsonify(rows)


@app.get("/api/charts")
def charts():
    """Return filter-aware chart series for the dashboard (Chart.js renders them)."""
    where, params = build_filter()
    return jsonify({
        "brand": run_query(
            f"SELECT brand AS label, ROUND(AVG(price_lakh),2) AS value FROM cars{where} "
            f"GROUP BY brand ORDER BY value DESC LIMIT 8", tuple(params)),
        "fuel": run_query(
            f"SELECT fuel AS label, COUNT(*) AS value FROM cars{where} "
            f"GROUP BY fuel ORDER BY value DESC", tuple(params)),
        "transmission": run_query(
            f"SELECT transmission AS label, ROUND(AVG(price_lakh),2) AS value FROM cars{where} "
            f"GROUP BY transmission ORDER BY value DESC", tuple(params)),
        "year": run_query(
            f"SELECT year AS label, ROUND(AVG(price_lakh),2) AS value FROM cars{where} "
            f"GROUP BY year ORDER BY year", tuple(params)),
        "usage": run_query(
            f"SELECT CAST(km_driven/20000 AS INTEGER)*20000 AS bucket, "
            f"ROUND(AVG(price_lakh),2) AS value, COUNT(*) AS cars FROM cars{where} "
            f"GROUP BY bucket ORDER BY bucket", tuple(params)),
    })


@app.get("/api/insights")
def insights():
    results = []
    for title, sql in load_queries():
        # The SQL file is project-owned and contains SELECT statements only.
        if not sql.lstrip().lower().startswith("select"):
            continue
        results.append({"title": title, "rows": run_query(sql)})
    return jsonify(results)


@app.errorhandler(500)
def internal_error(error):
    app.logger.exception("Unexpected application error: %s", error)
    return jsonify({"error": "An internal server error occurred."}), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
