
import asyncio
import aiosqlite
import httpx
import json
import os

DB_PATH = "data/dy2scroll.db"

async def test():
    if not os.path.exists(DB_PATH):
        print(f"DB not found at {DB_PATH}")
        return

    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT access_key, extra FROM sessions ORDER BY created_at DESC LIMIT 1") as cursor:
            row = await cursor.fetchone()
            if not row:
                print("No session found")
                return
            access_key, extra_json = row
            extra = json.loads(extra_json)

    print(f"Access Key: {access_key}")
    
    print(f"Access Key: {access_key}")
    
    # Test App Dynamic Feed
    url = "https://api.bilibili.com/x/polymer/app-dynamic/v1/feed/all"
    params = {
        "access_key": access_key,
        "type": "video"
    }
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    }
    
    print(f"Requesting {url} with access_key...")
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, params=params, headers=headers)
        print(f"Status: {resp.status_code}")
        print(f"Body: {resp.text[:200]}")
        
        if resp.status_code == 200:
             try:
                 data = resp.json()
                 if data["code"] == 0:
                     with open("app_dynamic_dump.json", "w", encoding="utf-8") as f:
                         json.dump(data, f, indent=2, ensure_ascii=False)
                     print("Dumped to app_dynamic_dump.json")
                 else:
                     print(f"Error Code: {data['code']} Message: {data['message']}")
             except:
                 pass

if __name__ == "__main__":
    asyncio.run(test())
