from flask import Flask, request, jsonify
import sqlite3
import logging
from nl2sql import build_sql  # <-- You’ll implement or plug in a model here

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

DB_PATH = "ipl_data.db"  # Path to your SQLite DB

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# Health check
@app.route("/health")
def health():
    return {"status": "ok"}

# Root
@app.route("/")
def home():
    return "Dynamic IPL MCP Server running! Use POST /query."

# Query endpoint (Dynamic SQL generation)
@app.route("/query", methods=["POST"])
def query():
    data = request.get_json(force=True) or {}
    question = data.get("question", "")

    if not question:
        return jsonify({"error": "No question provided"}), 400

    try:
        # Convert NL → SQL dynamically
        sql, params = build_sql(question)  # <-- NLP module handles query mapping
        app.logger.info(f"NL: {question} | SQL: {sql} | Params: {params}")

        with get_conn() as conn:
            cur = conn.execute(sql, params)
            rows = [dict(r) for r in cur.fetchall()]

        return jsonify({"answer": rows, "sql": sql, "params": params})

    except Exception as e:
        app.logger.error(f"Error: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=True)
