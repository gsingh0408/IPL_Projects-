import sqlite3
import sys
import json
import re

DB_PATH = "ipl.db"

# Mapping of keywords → SQL templates
QUERY_MAP = {
    "top scorer": """
        SELECT p.player_name, SUM(d.runs_scored) AS total_runs
        FROM deliveries d
        JOIN players p ON d.batter_id = p.id
        GROUP BY p.player_name
        ORDER BY total_runs DESC
        LIMIT 1;
    """,
    "most wickets": """
        SELECT p.player_name, COUNT(*) AS wickets
        FROM deliveries d
        JOIN players p ON d.bowler_id = p.id
        WHERE d.is_wicket = 1
        GROUP BY p.player_name
        ORDER BY wickets DESC
        LIMIT 1;
    """,
    "highest score": """
        SELECT m.id, t1.team_name, SUM(d.total_runs) AS team_runs
        FROM matches m
        JOIN innings i ON m.id = i.match_id
        JOIN deliveries d ON i.id = d.inning_id
        JOIN teams t1 ON i.batting_team_id = t1.id
        GROUP BY m.id, t1.team_name
        ORDER BY team_runs DESC
        LIMIT 1;
    """,
    "most wins": """
        SELECT t.team_name, COUNT(*) AS wins
        FROM matches m
        JOIN teams t ON m.winner_id = t.id
        GROUP BY t.team_name
        ORDER BY wins DESC
        LIMIT 1;
    """,
    "matches in": """
        SELECT m.match_date, m.venue, t1.team_name, t2.team_name
        FROM matches m
        JOIN teams t1 ON m.team1_id = t1.id
        JOIN teams t2 ON m.team2_id = t2.id
        WHERE lower(m.venue) LIKE ?;
    """
}

def run_query(query, params=None):
    """Execute SQL query and return results."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(query, params or [])
    results = cursor.fetchall()
    conn.close()
    return results

def answer_question(question):
    q = question.lower()

    for key, sql in QUERY_MAP.items():
        if key in q:
            if key == "matches in":
                # Extract city name
                match = re.search(r"matches in (.+)", q)
                city = match.group(1).strip() if match else ""
                return run_query(sql, (f"%{city.lower()}%",))
            else:
                return run_query(sql)

    return {"error": "Sorry, I don’t understand that question."}

# ---- JSON-RPC handler ----
if __name__ == "__main__":
    raw_input = sys.stdin.read()
    data = json.loads(raw_input)

    question = data["params"]["question"]
    result = answer_question(question)

    print(json.dumps({"jsonrpc": "2.0", "id": data.get("id"), "result": result}))
