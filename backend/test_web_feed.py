import sqlite3
import json
import httpx
import sys

# Get session (Cookies)
conn = sqlite3.connect('data/dy2scroll.db')
row = conn.execute('SELECT extra FROM sessions ORDER BY created_at DESC LIMIT 1').fetchone()
if not row:
    print("No session found")
    sys.exit(1)

extra = json.loads(row[0])
cookies = {}
if "cookie_info" in extra:
    for c in extra["cookie_info"]["cookies"]:
        cookies[c["name"]] = c["value"]
else:
    print("No cookie_info")
    sys.exit(1)

URL = "https://api.bilibili.com/x/polymer/web-dynamic/v1/feed/all"
params = {
    "timezone_offset": "-480",
    "type": "video",
    "page": "1"
}

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Referer": "https://www.bilibili.com/"
}

print("Testing Web API Feed...")
try:
    resp = httpx.get(URL, params=params, cookies=cookies, headers=headers)
    print(f"Status: {resp.status_code}")
    data = resp.json()
    if data['code'] == 0:
        items = data['data']['items']
        print(f"Success! Got {len(items)} items")
        if items:
            print(json.dumps(items[0], indent=2, ensure_ascii=False))
    else:
        print("Error:", data)

except Exception as e:
    print(f"Exception: {e}")
