from cwa_parser import fetch_agri_forecasts

url = "https://opendata.cwa.gov.tw/fileapi/v1/opendataapi/F-A0010-001?Authorization=CWA-089BD464-7FD8-4B0B-A7C2-D8F8DE7C3C8F&downloadType=WEB&format=JSON"
recs = fetch_agri_forecasts(url=url, insecure=True)
print('parsed locations:', len(recs))
for r in recs:
    name = r.get('locationName')
    maxd = r.get('max_daily', [])
    mind = r.get('min_daily', [])
    print(f"- {name}: max_daily={len(maxd)}, min_daily={len(mind)}")
    if maxd:
        print('  sample max_daily[0]:', maxd[0])
    if mind:
        print('  sample min_daily[0]:', mind[0])
    print()
