from cwa_parser import fetch_agri_forecasts
from cwa_db import insert_forecast_record, DEFAULT_DB

url = "https://opendata.cwa.gov.tw/fileapi/v1/opendataapi/F-A0010-001?Authorization=CWA-089BD464-7FD8-4B0B-A7C2-D8F8DE7C3C8F&downloadType=WEB&format=JSON"
recs = fetch_agri_forecasts(url=url, insecure=True)
print('parsed locations:', len(recs))
inserted = 0
for r in recs:
    loc = r.get('locationName') or '-'
    if r.get('max_daily'):
        for i, (lbl, val) in enumerate(r.get('max_daily', [])):
            day_label = lbl or f'day{i+1}'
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
            insert_forecast_record(DEFAULT_DB, loc, day_label, maxv, minv, raw=r.get('raw'))
            inserted += 1
    elif r.get('min_daily'):
        for i, (lbl, val) in enumerate(r.get('min_daily', [])):
            day_label = lbl or f'day{i+1}'
            try:
                minv = float(val) if val is not None else None
            except Exception:
                minv = None
            insert_forecast_record(DEFAULT_DB, loc, day_label, None, minv, raw=r.get('raw'))
            inserted += 1

print('inserted records:', inserted)
