from cwa_db import init_db, insert_station_observation, get_recent_observations
from cwa_parser import fetch_station_observations

DB = 'data.db'
URL = 'https://opendata.cwa.gov.tw/fileapi/v1/opendataapi/O-A0001-001?Authorization=CWA-089BD464-7FD8-4B0B-A7C2-D8F8DE7C3C8F&downloadType=WEB&format=JSON'

init_db(DB)
print('Fetching station observations from API...')
recs = fetch_station_observations(URL, insecure=True)
print('Parsed station count:', len(recs))
inserted = 0
for r in recs:
    try:
        insert_station_observation(DB, r)
        inserted += 1
    except Exception as e:
        print('Insert failed for', r.get('stationName'), e)

print('Attempted inserts (counted):', inserted)
print('DB sample rows:')
rows = get_recent_observations(DB, limit=10)
for row in rows:
    print(row)
