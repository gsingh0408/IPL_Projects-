import json, os, re, argparse, sqlite3
from typing import Optional

def slug(s): 
    return re.sub(r"\s+"," ", s or "").strip()

SCHEMA_SQL = """
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS teams (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE
);
CREATE TABLE IF NOT EXISTS players (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE
);
CREATE TABLE IF NOT EXISTS matches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cricsheet_id TEXT UNIQUE,
    city TEXT,
    date TEXT,
    venue TEXT,
    toss_winner_id INTEGER,
    toss_decision TEXT,
    winner_id INTEGER,
    win_margin INTEGER,
    win_by_type TEXT,
    player_of_match_id INTEGER,
    team1_id INTEGER,
    team2_id INTEGER
);
CREATE TABLE IF NOT EXISTS innings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id INTEGER,
    batting_team_id INTEGER,
    inning_number INTEGER
);
CREATE TABLE IF NOT EXISTS deliveries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    inning_id INTEGER,
    over_number INTEGER,
    ball_number INTEGER,
    batter_id INTEGER,
    bowler_id INTEGER,
    non_striker_id INTEGER,
    runs_scored INTEGER,
    extra_runs INTEGER,
    total_runs INTEGER,
    is_wicket INTEGER DEFAULT 0,
    wicket_kind TEXT,
    player_out_id INTEGER
);
"""

def get_or_create_id(conn: sqlite3.Connection, table: str, name: Optional[str]) -> Optional[int]:
    if not name:
        return None
    name = slug(name)
    row = conn.execute(f"SELECT id FROM {table} WHERE name=?;", (name,)).fetchone()
    if row:
        return row[0]
    cur = conn.execute(f"INSERT INTO {table} (name) VALUES (?);", (name,))
    return cur.lastrowid

def load_folder(raw_dir: str, db_path: str) -> str:
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.executescript(SCHEMA_SQL)

        files = [f for f in os.listdir(raw_dir) if f.endswith(".json")]
        if not files:
            raise FileNotFoundError("No JSON files in raw_dir")

        for fname in sorted(files):
            data = json.load(open(os.path.join(raw_dir, fname), "r", encoding="utf-8"))
            info = data.get("info", {})
            cricsheet_id = str(info.get("match_id") or fname)
            city = slug(info.get("city"))
            date = str(info.get("dates", [None])[0])
            venue = slug(info.get("venue"))
            toss = info.get("toss", {})
            toss_winner_id = get_or_create_id(conn, "teams", toss.get("winner"))
            toss_decision = slug(toss.get("decision"))
            outcome = info.get("outcome", {})
            winner_id = get_or_create_id(conn, "teams", outcome.get("winner"))
            win_by = outcome.get("by", {})
            win_margin = None
            win_by_type = None
            if isinstance(win_by, dict) and win_by:
                win_by_type, win_margin = list(win_by.items())[0]
            pom = info.get("player_of_match")
            if isinstance(pom, list):
                pom = pom[0] if pom else None
            player_of_match_id = get_or_create_id(conn, "players", pom)
            teams = info.get("teams", [])
            team1_id = get_or_create_id(conn, "teams", teams[0] if len(teams)>0 else None)
            team2_id = get_or_create_id(conn, "teams", teams[1] if len(teams)>1 else None)

            conn.execute(
                """INSERT OR IGNORE INTO matches
                   (cricsheet_id, city, date, venue, toss_winner_id, toss_decision,
                    winner_id, win_margin, win_by_type, player_of_match_id, team1_id, team2_id)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?);""",
                (cricsheet_id, city, date, venue, toss_winner_id, toss_decision,
                 winner_id, win_margin, win_by_type, player_of_match_id, team1_id, team2_id)
            )
            match_id = conn.execute("SELECT id FROM matches WHERE cricsheet_id=?;", (cricsheet_id,)).fetchone()[0]

            for idx, inn in enumerate(data.get("innings", []), start=1):
                batting_team_id = get_or_create_id(conn, "teams", inn.get("team"))
                cur = conn.execute(
                    "INSERT INTO innings (match_id, batting_team_id, inning_number) VALUES (?,?,?);",
                    (match_id, batting_team_id, idx)
                )
                inning_id = cur.lastrowid
                for over in inn.get("overs", []):
                    over_no = int(over.get("over", 0))
                    for b_idx, d in enumerate(over.get("deliveries", []), start=1):
                        batter_id = get_or_create_id(conn, "players", d.get("batter"))
                        bowler_id = get_or_create_id(conn, "players", d.get("bowler"))
                        non_id = get_or_create_id(conn, "players", d.get("non_striker"))
                        runs = d.get("runs", {})
                        total = int(runs.get("total", 0))
                        batter_runs = int(runs.get("batter", 0))
                        extra_runs = int(runs.get("extras", 0))
                        wickets = d.get("wickets", [])
                        is_wicket = 1 if wickets else 0
                        w_kind = wickets[0].get("kind") if wickets else None
                        player_out = wickets[0].get("player_out") if wickets else None
                        player_out_id = get_or_create_id(conn, "players", player_out) if player_out else None

                        conn.execute(
                            """INSERT INTO deliveries
                               (inning_id, over_number, ball_number, batter_id, bowler_id, non_striker_id,
                                runs_scored, extra_runs, total_runs, is_wicket, wicket_kind, player_out_id)
                               VALUES (?,?,?,?,?,?,?,?,?,?,?,?);""",
                            (inning_id, over_no, b_idx, batter_id, bowler_id, non_id,
                             batter_runs, extra_runs, total, is_wicket, w_kind, player_out_id)
                        )

        conn.commit()
    return db_path

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--db", required=True)
    args = ap.parse_args()
    out = load_folder(args.raw, args.db)
    print(f"Loaded data into {out}")
