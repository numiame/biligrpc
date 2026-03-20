import sqlite3
import json
import httpx
import hashlib
import time
import sys
import os
from pathlib import Path

# Add app/proto to path
sys.path.insert(0, str(Path("app/proto").resolve()))
from app.grpc_client import grpc_client

# iOS Key (iPhone)
APP_KEY = "27eb53fc9058f8c3"
APP_SEC = "c2ed53a74eeefe3cf99fbd01d8c9c375"

URL = "https://passport.bilibili.com/login/app/third"

def sign_params(params):
    params['appkey'] = APP_KEY
    if 'sign' in params:
        del params['sign']
    params['ts'] = str(int(time.time()))
    s = sorted(params.items())
    query = '&'.join(f"{k}={v}" for k, v in s)
    sign = hashlib.md5((query + APP_SEC).encode()).hexdigest()
    params['sign'] = sign
    return params

# Get session and cookies
conn = sqlite3.connect('data/dy2scroll.db')
row = conn.execute('SELECT extra FROM sessions ORDER BY created_at DESC LIMIT 1').fetchone()
if not row:
    print("No session found")
    sys.exit(1)

extra = json.loads(row[0])
print("Extra keys:", extra.keys())

cookies = {}
if "cookie_info" in extra:
    for c in extra["cookie_info"]["cookies"]:
        cookies[c["name"]] = c["value"]
else:
    print("No cookie_info in extra")
    sys.exit(1)

print(f"Got cookies: {list(cookies.keys())}")

API_PARAMS = [
    "http://link.acg.tv/forum.php",
    ""
]

for api_val in API_PARAMS:
    print(f"\nTesting api param: '{api_val}'")
    params = {'api': api_val}
    params = sign_params(params)

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    
    try:
        resp = httpx.get(URL, params=params, cookies=cookies, headers=headers)
        print(f"Response Status: {resp.status_code}")
        data = resp.json()
        
        if data['code'] != 0:
            print("Exchange failed:", data)
        else:
            print("EXCHANGE SUCCESS!")
            new_access_key = data['data']['access_token']
            print(f"New Access Key: {new_access_key}")
            
            # Test gRPC
            print("Testing gRPC with new key...")
            res = grpc_client.dyn_video(access_key=new_access_key, mid=7965443)
            if "error" in res:
                print("gRPC Error:", res)
            else:
                print(f"gRPC Success! Got {len(res.get('items', []))} items")
            
            sys.exit(0) # Exit on first success

    except Exception as e:
        print(f"Exception: {e}")

print("\nAll attempts failed.")
