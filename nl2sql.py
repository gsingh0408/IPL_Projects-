import re
from typing import Tuple, List, Any

def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").lower()).strip()

def build_sql(nl: str) -> Tuple[str, List[Any]]:
    q = _norm(nl)

    if "show me all matches" in q:
        return ("SELECT id, date, venue, city FROM matches ORDER BY date;", [])

    if "won the most matches" in q:
        return ("""
            SELECT t.name AS team, COUNT(*) AS wins
            FROM matches m
            JOIN teams t ON t.id = m.winner_id
            WHERE m.winner_id IS NOT NULL
            GROUP BY t.name
            ORDER BY wins DESC
            LIMIT 1;
        """, [])

    if "highest total score" in q:
        return ("""
            SELECT m.id AS match_id, MAX(s.total) AS max_total FROM (
              SELECT i.match_id, SUM(d.total_runs) AS total
              FROM innings i JOIN deliveries d ON d.inning_id=i.id
              GROUP BY i.id
            ) s JOIN matches m ON m.id=s.match_id
            GROUP BY m.id ORDER BY max_total DESC LIMIT 1;
        """, [])

    if "played in " in q:
        m = re.search(r"played in ([a-z\s]+)", q)
        city = (m.group(1).strip() if m else q.split("played in",1)[1].strip()).rstrip("?")
        return ("SELECT id, date, venue, city FROM matches WHERE lower(city) LIKE ? ORDER BY date;", [f"%{city.lower()}%"])

    if "scored the most runs" in q:
        return ("""
            SELECT p.name, SUM(d.runs_scored) AS runs
            FROM deliveries d JOIN players p ON p.id=d.batter_id
            GROUP BY p.name ORDER BY runs DESC LIMIT 1;
        """, [])

    if "took the most wickets" in q:
        return ("""
            SELECT p.name, COUNT(*) AS wickets
            FROM deliveries d JOIN players p ON p.id=d.bowler_id
            WHERE d.is_wicket=1
            GROUP BY p.name ORDER BY wickets DESC LIMIT 1;
        """, [])

    m = re.search(r"show me (.+?)'s batting stats", q)
    if m:
        name = m.group(1).strip()
        return ("""
            SELECT p.name, COUNT(DISTINCT i.match_id) AS matches, SUM(d.runs_scored) AS runs,
                   SUM(CASE WHEN d.runs_scored=4 THEN 1 ELSE 0 END) AS fours,
                   SUM(CASE WHEN d.runs_scored=6 THEN 1 ELSE 0 END) AS sixes
            FROM deliveries d
            JOIN players p ON p.id=d.batter_id
            JOIN innings i ON i.id=d.inning_id
            WHERE lower(p.name) LIKE ?
            GROUP BY p.name ORDER BY runs DESC;
        """, [f"%{name.lower()}%"])

    if "best bowling figures" in q:
        return ("""
            SELECT p.name, i.match_id,
                   SUM(CASE WHEN d.is_wicket=1 THEN 1 ELSE 0 END) AS wickets,
                   SUM(d.total_runs) AS runs_conceded
            FROM deliveries d
            JOIN players p ON p.id=d.bowler_id
            JOIN innings i ON i.id=d.inning_id
            GROUP BY p.name, i.match_id
            ORDER BY wickets DESC, runs_conceded ASC LIMIT 1;
        """, [])

    if "average first innings score" in q:
        return ("""
            WITH first_innings AS (
                SELECT i.id AS inning_id, i.match_id
                FROM innings i
                WHERE i.inning_number = 1
            )
            SELECT AVG(s.total) AS avg_first_innings
            FROM (
              SELECT fi.match_id, SUM(d.total_runs) AS total
              FROM first_innings fi
              JOIN deliveries d ON d.inning_id = fi.inning_id
              GROUP BY fi.match_id
            ) s;
        """, [])

    if "venue has the highest scoring matches" in q:
        return ("""
            SELECT m.venue, AVG(s.total) AS avg_total
            FROM (
              SELECT i.match_id, SUM(d.total_runs) AS total
              FROM innings i JOIN deliveries d ON d.inning_id=i.id
              GROUP BY i.match_id
            ) s JOIN matches m ON m.id=s.match_id
            GROUP BY m.venue ORDER BY avg_total DESC LIMIT 1;
        """, [])

    if "show me all centuries" in q:
        return ("""
            SELECT p.name, i.match_id, SUM(d.runs_scored) AS runs
            FROM deliveries d
            JOIN players p ON p.id=d.batter_id
            JOIN innings i ON i.id=d.inning_id
            GROUP BY p.name, i.match_id
            HAVING SUM(d.runs_scored) >= 100
            ORDER BY runs DESC;
        """, [])

    if "most successful chase target" in q:
        return ("""
            WITH first_innings AS (
              SELECT match_id, SUM(total_runs) AS target
              FROM deliveries d JOIN innings i ON i.id=d.inning_id
              WHERE i.inning_number=1
              GROUP BY match_id
            ),
            result AS (
              SELECT m.id AS match_id, f.target, t.name AS winner
              FROM matches m
              JOIN first_innings f ON f.match_id=m.id
              JOIN teams t ON t.id=m.winner_id
            )
            SELECT target, COUNT(*) AS times_success
            FROM result
            GROUP BY target
            ORDER BY times_success DESC, target DESC
            LIMIT 1;
        """, [])

    if "powerplay" in q:
        return ("""
            SELECT t.name AS team, i.match_id,
                   SUM(CASE WHEN d.over_number BETWEEN 1 AND 6 THEN d.total_runs ELSE 0 END) AS pp_runs
            FROM deliveries d
            JOIN innings i ON i.id=d.inning_id
            JOIN teams t ON t.id=i.batting_team_id
            GROUP BY t.name, i.match_id
            ORDER BY pp_runs DESC LIMIT 1;
        """, [])

    m = re.search(r"scorecard for match between ([a-z\s]+) and ([a-z\s]+)", q)
    if m:
        t1, t2 = m.group(1).strip(), m.group(2).strip()
        return ("""
            SELECT m.id, m.date, m.venue, t1.name AS team1, t2.name AS team2, tw.name AS winner
            FROM matches m
            JOIN teams t1 ON t1.id=m.team1_id
            JOIN teams t2 ON t2.id=m.team2_id
            LEFT JOIN teams tw ON tw.id=m.winner_id
            WHERE (lower(t1.name) LIKE ? AND lower(t2.name) LIKE ?)
               OR (lower(t1.name) LIKE ? AND lower(t2.name) LIKE ?);
        """, [f"%{t1.lower()}%", f"%{t2.lower()}%", f"%{t2.lower()}%", f"%{t1.lower()}%"])

    if "sixes were hit in the final" in q:
        return ("""
            WITH last_match AS (
              SELECT id FROM matches ORDER BY date DESC LIMIT 1
            )
            SELECT COUNT(*) AS sixes
            FROM deliveries d JOIN innings i ON i.id=d.inning_id
            WHERE i.match_id = (SELECT id FROM last_match) AND d.runs_scored=6;
        """, [])

    if "closest match" in q and ("winning margin" in q or "margin" in q):
        return ("""
            SELECT id, date, venue, win_margin, win_by_type
            FROM matches
            WHERE win_margin IS NOT NULL
            ORDER BY ABS(win_margin) ASC LIMIT 1;
        """, [])

    if "partnerships over 100" in q:
        return ("""
            SELECT i.match_id, SUM(d.total_runs) AS partnership_runs
            FROM deliveries d
            JOIN innings i ON i.id=d.inning_id
            GROUP BY i.match_id
            HAVING partnership_runs > 100
            ORDER BY partnership_runs DESC;
        """, [])

    return ("SELECT date, venue, city FROM matches ORDER BY date DESC LIMIT 5;", [])
