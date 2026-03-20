import sqlite3
import json
import sys
import os
from pathlib import Path

# Add app/proto to path
sys.path.insert(0, str(Path("app/proto").resolve()))

from app.grpc_client import grpc_client

# Get session and cookies
conn = sqlite3.connect('data/dy2scroll.db')
row = conn.execute('SELECT extra FROM sessions ORDER BY created_at DESC LIMIT 1').fetchone()
if not row:
    print("No session found")
    sys.exit(1)

extra = json.loads(row[0])
cookie_str = ""
if "cookie_info" in extra:
    cookies = []
    for c in extra["cookie_info"]["cookies"]:
        cookies.append(f"{c['name']}={c['value']}")
    cookie_str = "; ".join(cookies)

print(f"Testing gRPC with Cookie: {cookie_str[:50]}...")
res = grpc_client.dyn_video(cookie=cookie_str, mid=7965443)

if "error" in res:
    print("gRPC Error:", res)
else:
    print(f"gRPC Success! Got {len(res.get('items', []))} items")
    if len(res.get("items", [])) > 0:
        print("First item:", res["items"][0]["title"])
