import json
import os
import sqlite3
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from flask import Flask, current_app, g, jsonify, render_template, request


QUOTE_API_URL = "https://dummyjson.com/quotes/random"


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def init_db(app):
    os.makedirs(os.path.dirname(os.path.abspath(app.config["DATABASE"])), exist_ok=True)
    connection = sqlite3.connect(app.config["DATABASE"])
    try:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS quotes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                quote TEXT NOT NULL,
                author TEXT NOT NULL,
                created_at TEXT NOT NULL
            )"""
        )
        connection.commit()
    finally:
        connection.close()


def fetch_random_quote():
    api_request = Request(
        QUOTE_API_URL,
        headers={"Accept": "application/json", "User-Agent": "RandomQuoteGenerator/1.0"},
    )
    with urlopen(api_request, timeout=10) as response:
        payload = json.loads(response.read().decode("utf-8"))

    quote = payload.get("quote")
    author = payload.get("author")
    if not isinstance(quote, str) or not quote.strip():
        raise ValueError("The quote service returned an invalid quote.")
    if not isinstance(author, str) or not author.strip():
        raise ValueError("The quote service returned an invalid author.")
    return {"quote": quote.strip(), "author": author.strip()}


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=os.environ.get(
            "DATABASE_PATH", os.path.join(app.root_path, "database.db")
        )
    )
    if test_config:
        app.config.update(test_config)
    init_db(app)

    @app.teardown_appcontext
    def close_db(_error=None):
        connection = g.pop("db", None)
        if connection is not None:
            connection.close()

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/quote")
    def random_quote():
        try:
            return jsonify(fetch_random_quote())
        except (HTTPError, URLError, TimeoutError, ValueError, json.JSONDecodeError) as error:
            current_app.logger.warning("Quote service request failed: %s", error)
            return jsonify(error="A quote could not be fetched. Check your connection and try again."), 502
        except Exception:
            current_app.logger.exception("Unexpected error while fetching a quote")
            return jsonify(error="The quote service is temporarily unavailable."), 502

    @app.post("/api/save-quote")
    def save_quote():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify(error="A JSON quote and author are required."), 400

        quote = payload.get("quote")
        author = payload.get("author")
        if not isinstance(quote, str) or not quote.strip():
            return jsonify(error="Quote must be a non-empty string."), 400
        if not isinstance(author, str) or not author.strip():
            return jsonify(error="Author must be a non-empty string."), 400

        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        try:
            connection = get_db()
            cursor = connection.execute(
                "INSERT INTO quotes (quote, author, created_at) VALUES (?, ?, ?)",
                (quote.strip(), author.strip(), created_at),
            )
            connection.commit()
            saved = connection.execute(
                "SELECT id, quote, author, created_at FROM quotes WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()
            return jsonify(dict(saved)), 201
        except sqlite3.Error:
            current_app.logger.exception("Could not save quote")
            return jsonify(error="The quote could not be saved. Please try again."), 500

    @app.get("/api/history")
    def quote_history():
        try:
            rows = get_db().execute(
                "SELECT id, quote, author, created_at FROM quotes ORDER BY id DESC"
            ).fetchall()
            return jsonify(quotes=[dict(row) for row in rows])
        except sqlite3.Error:
            current_app.logger.exception("Could not load quote history")
            return jsonify(error="Quote history could not be loaded."), 500

    @app.delete("/api/history")
    def clear_history():
        try:
            connection = get_db()
            connection.execute("DELETE FROM quotes")
            connection.commit()
            return jsonify(message="Quote history cleared.")
        except sqlite3.Error:
            current_app.logger.exception("Could not clear quote history")
            return jsonify(error="Quote history could not be cleared."), 500

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")