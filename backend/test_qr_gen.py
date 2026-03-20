import hashlib
import time
import httpx
import sys

# iOS Key (iPhone)
IOS_KEY = "27eb53fc9058f8c3"
IOS_SEC = "c2ed53a74eeefe3cf99fbd01d8c9c375"

# Android Key (Pink)
AND_KEY = "1d8b6e7d45233436"
AND_SEC = "560c52ccd288fed045859ed18bffd973"

URL = "https://passport.bilibili.com/x/passport-tv-login/qrcode/auth_code"

def sign(params, sec):
    params['ts'] = str(int(time.time()))
    sorted_params = sorted(params.items())
    query = "&".join(f"{k}={v}" for k, v in sorted_params)
    sign = hashlib.md5((query + sec).encode()).hexdigest()
    params['sign'] = sign
    return params

def test_key(name, key, sec, mobi_app):
    print(f"Testing {name}...")
    params = {
        "appkey": key,
        "local_id": "0",
        "mobi_app": mobi_app,
    }
    params = sign(params, sec)
    
    try:
        resp = httpx.post(URL, data=params)
        print(f"Status: {resp.status_code}")
        print(f"Body: {resp.text}")
    except Exception as e:
        print(f"Error: {e}")

print("--- Check iOS ---")
test_key("iOS", IOS_KEY, IOS_SEC, "iphone")

print("\n--- Check Android ---")
test_key("Android", AND_KEY, AND_SEC, "android")
