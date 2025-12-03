from cwa_parser import fetch_json
import json

url = "https://opendata.cwa.gov.tw/fileapi/v1/opendataapi/F-A0010-001?Authorization=CWA-089BD464-7FD8-4B0B-A7C2-D8F8DE7C3C8F&downloadType=WEB&format=JSON"
try:
    data = fetch_json(url, insecure=True)
except Exception as e:
    print('ERROR fetching:', e)
    raise

print('Top-level type:', type(data))
if isinstance(data, dict):
    keys = list(data.keys())
    print('Top-level keys:', keys[:20])

# Helper to search for lists/dicts named 'location' or containing 'locationName'
from collections import deque

q = deque([((), data)])
found = []
while q and len(found) < 20:
    path, node = q.popleft()
    if isinstance(node, dict):
        for k, v in node.items():
            nk = path + (k,)
            if k.lower() in ('location', 'locations', 'weatherforecasts', 'agrweatherforecasts', 'weatherforecast'):
                found.append((nk, type(v), (len(v) if isinstance(v, list) else None)))
            if isinstance(v, (dict, list)):
                q.append((nk, v))
    elif isinstance(node, list):
        for i, v in enumerate(node[:5]):
            nk = path + (f'[{i}]',)
            if isinstance(v, dict) and 'locationName' in v:
                found.append((nk, type(v), 'has locationName'))
            if isinstance(v, (dict, list)):
                q.append((nk, v))

print('\nFound candidate paths (up to 20):')
for p, t, info in found:
    print(' ->', '/'.join(p), '|', t, '|', info)

# Try to find first item with 'locationName' and show its keys
def find_first_with_key(obj, key):
    if isinstance(obj, dict):
        if key in obj:
            return obj
        for v in obj.values():
            r = find_first_with_key(v, key)
            if r:
                return r
    elif isinstance(obj, list):
        for item in obj:
            r = find_first_with_key(item, key)
            if r:
                return r
    return None

item = find_first_with_key(data, 'locationName')
if item:
    print('\nSample location item keys:', list(item.keys())[:50])
    print('\nSample location item (pretty):')
    print(json.dumps(item, ensure_ascii=False, indent=2)[:2000])
else:
    print('\nNo item with locationName found; searching for any dict with numeric daily arrays...')

# If no locationName, print a small sample of the JSON
print('\n--- Full data preview (first 3000 chars) ---')
print(json.dumps(data, ensure_ascii=False)[:3000])
