import sys
import os
from pathlib import Path
import sqlite3
import json
import httpx

# Add app/proto to path
sys.path.insert(0, str(Path("app/proto").resolve()))
from app import grpc_client as client_module

# TV Constants
TV_APP_KEY = "4409e2ce8ffd12b8"
TV_MOBI_APP = "android_tv_yst"
TV_PLATFORM = "android"

# Monkeypatch constants
client_module.APP_KEY = TV_APP_KEY
client_module.MOBI_APP = TV_MOBI_APP
client_module.PLATFORM = TV_PLATFORM

# Get session (TV Access Key)
conn = sqlite3.connect('data/dy2scroll.db')
row = conn.execute('SELECT access_key, user_id FROM sessions ORDER BY created_at DESC LIMIT 1').fetchone()

if not row:
    print("No session found")
    sys.exit(1)

access_key, mid = row
print(f"Using Access Key: {access_key[:5]}... MID: {mid}")

# Get known video info
BVID = "BV17x411w7KC"
print(f"Fetching info for {BVID}...")
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}
v_resp = httpx.get(f"https://api.bilibili.com/x/web-interface/view?bvid={BVID}", headers=headers)
v_data = v_resp.json()
if v_data['code'] != 0:
    print("Error fetching video info")
    sys.exit(1)

aid = v_data['data']['aid']
cid = v_data['data']['cid']
print(f"Got AID: {aid}, CID: {cid}")

# Test PlayView
print("Testing PlayView with TV Metadata...")
res = client_module.grpc_client.play_view(access_key=access_key, mid=mid, aid=aid, cid=cid)

if "error" in res:
    print("PlayView Error:", res)
else:
    print("PlayView Success!")
    # print(res) # Too big
    if "streams" in res:
        print(f"Got {len(res['streams'])} streams")
        print("First stream quality:", res['streams'][0]['quality'])
