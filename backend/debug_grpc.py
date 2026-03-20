import sys
import os
from pathlib import Path

# Add app/proto to path
sys.path.insert(0, str(Path("app/proto").resolve()))

from app.grpc_client import grpc_client

ACCESS_KEY = "97466d3138abdf5022c5d4b110785c22"
MID = 7965443

print(f"Testing DynVideo for MID={MID}...")
res = grpc_client.dyn_video(access_key=ACCESS_KEY, mid=MID)

if "error" in res:
    print("ERROR:", res)
else:
    print(f"Success! Got {len(res.get('items', []))} items.")
    if len(res.get("items", [])) > 0:
        print("First item:", res["items"][0]["title"])
    else:
        print("Response structure:", res.keys())

print("\nTesting DynAll...")
res_all = grpc_client.dyn_all(access_key=ACCESS_KEY, mid=MID)
if "error" in res_all:
    print("ERROR ALL:", res_all)
else:
    print(f"Success ALL! Got {len(res_all.get('items', []))} items.")
