import argparse, sqlite3, logging
from flask import Flask, request, jsonify
from nl2sql import build_sql

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

def get_conn(db_path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

@app.get('/health')
def health():
    return {'status':'ok'}

@app.post('/sql')
def run_sql():
    payload = request.get_json(force=True) or {}
    sql = payload.get('sql','SELECT 1')
    params = payload.get('params',[])
    db = request.args.get('db', app.config.get('DB_PATH','./app/ipl.db'))
    with get_conn(db) as c:
        cur = c.execute(sql, params)
        rows = [dict(r) for r in cur.fetchall()]
    return jsonify({'rows': rows})

@app.post('/query')
def query():
    data = request.get_json(force=True) or {}
    nl = data.get('query','')
    db = request.args.get('db', app.config.get('DB_PATH','./app/ipl.db'))
    sql, params = build_sql(nl)
    app.logger.info('NL: %s | SQL: %s | params: %s', nl, sql, params)
    with get_conn(db) as c:
        cur = c.execute(sql, params)
        rows = [dict(r) for r in cur.fetchall()]
    return jsonify({'answer': rows, 'sql': sql, 'params': params})

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--db', default='./app/ipl.db')
    p.add_argument('--host', default='127.0.0.1')
    p.add_argument('--port', type=int, default=8080)
    a = p.parse_args()
    app.config['DB_PATH'] = a.db
    app.run(host=a.host, port=a.port, debug=True)

if __name__ == '__main__':
    main()
