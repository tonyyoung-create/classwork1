from cwa_db import init_db, get_forecasts
from cwa_parser import fetch_agri_forecasts
from cwa_db import insert_forecast_record

DB = 'data.db'
init_db(DB)
recs = fetch_agri_forecasts()
print('fetched forecast records:', len(recs))
cnt = 0
for r in recs:
    loc = r.get('locationName') or '-'
    if r.get('max_daily'):
        for i, (lbl, val) in enumerate(r.get('max_daily', [])):
            day_label = lbl or f"day{i+1}"
            try:
                maxv = float(val) if val is not None else None
            except Exception:
                maxv = None
            minv = None
            if r.get('min_daily') and i < len(r.get('min_daily')):
                try:
                    minv = float(r.get('min_daily')[i][1])
                except Exception:
                    minv = None
            insert_forecast_record(DB, loc, day_label, maxv, minv, raw=r.get('raw'))
            cnt += 1
    elif r.get('min_daily'):
        for i, (lbl, val) in enumerate(r.get('min_daily', [])):
            day_label = lbl or f"day{i+1}"
            try:
                minv = float(val) if val is not None else None
            except Exception:
                minv = None
            insert_forecast_record(DB, loc, day_label, None, minv, raw=r.get('raw'))
            cnt += 1

print('inserted forecast day entries:', cnt)
print('db sample forecasts:', get_forecasts(DB, limit=5))
