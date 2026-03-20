import sys
import os
from pathlib import Path
import sqlite3
import json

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

# Test gRPC
print("Testing DynVideo with TV Metadata...")
# Note: dyn_video might fail if TV app doesn't support it, but let's try
res = client_module.grpc_client.dyn_video(access_key=access_key, mid=mid)

if "error" in res:
    print("DynVideo Error:", res)
    
    # Try DynAll as backup
    print("Testing DynAll with TV Metadata...")
    res_all = client_module.grpc_client.dyn_all(access_key=access_key, mid=mid)
    if "error" in res_all:
        print("DynAll Error:", res_all)
    else:
        print(f"DynAll Success! Got {len(res_all.get('items', []))} items")
else:
    print(f"DynVideo Success! Got {len(res.get('items', []))} items")
    if len(res.get("items", [])) > 0:
        print("First item:", res["items"][0]["title"])
