from cwa_parser import fetch_json

url_obs = "https://opendata.cwa.gov.tw/fileapi/v1/opendataapi/O-A0001-001?Authorization=CWA-089BD464-7FD8-4B0B-A7C2-D8F8DE7C3C8F&downloadType=WEB&format=JSON"
url_fore = "https://opendata.cwa.gov.tw/fileapi/v1/opendataapi/F-A0010-001?Authorization=CWA-089BD464-7FD8-4B0B-A7C2-D8F8DE7C3C8F&downloadType=WEB&format=JSON"

for u in (url_obs, url_fore):
    print('\n----', u, '----')
    try:
        data = fetch_json(u, insecure=True, timeout=20)
        if isinstance(data, dict):
            print('type=dict, keys:', list(data.keys())[:20])
        elif isinstance(data, list):
            print('type=list, len:', len(data))
        else:
            print('type:', type(data))
    except Exception as e:
        print('ERROR:', repr(e))
