import sqlite3

print('opening db')
conn = sqlite3.connect('data.db')
cur = conn.cursor()
print('cursor created')
try:
    cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
    rows = cur.fetchall()
    print('sqlite_master rows:', rows)
    tables = [r[0] for r in rows]
    print('tables list:', tables)
    print("contains 'forecasts'?", 'forecasts' in tables)
    if 'forecasts' in tables:
        print('about to count')
        cur.execute('SELECT COUNT(*) FROM forecasts')
        row = cur.fetchone()
        print('count row:', row)
        n = row[0]
        print('forecast rows in data.db:', n)
    else:
        print('forecasts table not found')
except Exception as e:
    print('ERROR:', repr(e))
finally:
    conn.close()
    print('closed')
