import sqlite3

conn = sqlite3.connect('data.db')
cur = conn.cursor()
try:
    cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [r[0] for r in cur.fetchall()]
    print('tables:', tables)
    if 'forecasts' in tables:
        cur.execute('SELECT COUNT(*) FROM forecasts')
        n = cur.fetchone()[0]
        print('forecast rows in data.db:', n)
    else:
        print('forecasts table not found')
except Exception as e:
    print('ERROR:', e)
finally:
    conn.close()
