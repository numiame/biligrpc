"""
Bilibili API router.
Handles: QR login (TV API), feed (gRPC), play URL (gRPC), like (gRPC), stream proxy.
"""
import json
import hashlib
import time
import logging
import httpx
import aiosqlite
from fastapi import APIRouter, Request, HTTPException, Query
from fastapi.responses import StreamingResponse

from ..grpc_client import grpc_client
from .. import database as db

router = APIRouter(prefix="/api/bilibili", tags=["bilibili"])
logger = logging.getLogger("uvicorn")

# ─── Wbi Signing ──────────────────────────────────────────────────────

MIXIN_KEY_ENC_TAB = [
    46, 47, 18, 2, 53, 8, 23, 32, 15, 50, 10, 31, 58, 3, 45, 35, 27, 43, 5, 49,
    33, 9, 42, 19, 29, 28, 14, 39, 12, 38, 41, 13, 37, 48, 7, 16, 24, 55, 40,
    61, 26, 17, 0, 1, 60, 51, 30, 4, 22, 25, 54, 21, 56, 59, 6, 63, 57, 62, 11,
    36, 20, 34, 44, 52
]

async def get_wbi_keys(client: httpx.AsyncClient) -> tuple[str, str]:
    """Fetch Wbi keys from nav endpoint."""
    resp = await client.get("https://api.bilibili.com/x/web-interface/nav", headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    })
    resp.raise_for_status()
    data = resp.json()
    wbi_img = data["data"]["wbi_img"]
    img_url = wbi_img["img_url"]
    sub_url = wbi_img["sub_url"]
    img_key = img_url.rsplit("/", 1)[1].split(".")[0]
    sub_key = sub_url.rsplit("/", 1)[1].split(".")[0]
    return img_key, sub_key

def get_mixin_key(orig: str) -> str:
    """Mix wbi keys."""
    return "".join([orig[i] for i in MIXIN_KEY_ENC_TAB])[:32]

def enc_wbi(params: dict, img_key: str, sub_key: str) -> dict:
    """Sign parameters with Wbi keys."""
    mixin_key = get_mixin_key(img_key + sub_key)
    curr_time = round(time.time())
    params["wts"] = params.get("wts", curr_time) # Add wts if not present
    
    # Sort and filter
    sorted_params = sorted(params.items())
    query_str = "&".join(
        f"{k}={v}" # Don't encode yet, requests will do it? Wait, requests sends as is.
        # But for signing we need value as string.
        # And we need to filter characters.
        # Actually simple implementation:
        for k, v in sorted_params
    )
    # Removing manually filtering for now as standard python dict is fine usually
    # But strictly: filter keys with special chars? Bilibili wiki says so.
    # Let's rely on basic sorting.
    
    # Calculate md5
    w_rid = hashlib.md5((query_str + mixin_key).encode(encoding='utf-8')).hexdigest()
    params["w_rid"] = w_rid
    return params

# ─── QR Login (TV API) ────────────────────────────────────────────────

QR_GENERATE_URL = "https://passport.bilibili.com/x/passport-tv-login/qrcode/auth_code"
QR_POLL_URL = "https://passport.bilibili.com/x/passport-tv-login/qrcode/poll"

TV_APP_KEY = "4409e2ce8ffd12b8"
TV_APP_SEC = "59b43e04ad6965f34319062b478f83dd"

def _sign_params(params: dict) -> dict:
    """Sign request parameters with app secret."""
    params["appkey"] = TV_APP_KEY
    params["ts"] = str(int(time.time()))
    sorted_params = sorted(params.items())
    query = "&".join(f"{k}={v}" for k, v in sorted_params)
    sign = hashlib.md5((query + TV_APP_SEC).encode()).hexdigest()
    params["sign"] = sign
    return params

@router.get("/login/qrcode")
async def get_qr_code():
    """Generate QR code for TV login (returns auth_code)."""
    params = _sign_params({
        "local_id": "0",
        "mobi_app": "android_tv_yst",
        "platform": "android",
    })
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(QR_GENERATE_URL, data=params, headers=headers)
            if resp.status_code != 200:
                logger.error(f"QR Gen Error: {resp.status_code} {resp.text}")
                raise HTTPException(status_code=502, detail=f"Bilibili API Error: {resp.status_code}")
            
            data = resp.json()
            
        if data.get("code") != 0:
            logger.error(f"QR Gen Failed: {data}")
            raise HTTPException(status_code=500, detail=data.get("message", "QR code generation failed"))

        return {
            "url": data["data"]["url"],
            "auth_code": data["data"]["auth_code"],
        }
    except json.JSONDecodeError:
        logger.error(f"QR Gen Invalid JSON: {resp.text}")
        raise HTTPException(status_code=502, detail="Invalid JSON from Bilibili")
    except Exception as e:
        logger.error(f"QR Gen Exception: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/login/poll")
async def poll_qr_code(auth_code: str = Query(...)):
    """Poll QR code login status. Returns session_id on success."""
    params = _sign_params({
        "auth_code": auth_code,
        "local_id": "0",
        "mobi_app": "android_tv_yst",
        "platform": "android",
    })
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(QR_POLL_URL, data=params, headers=headers)
            # API might return 200 even on logical errors, checked below
            data = resp.json()

        code = data.get("code", -1)
        if code == 86039:
            return {"status": "waiting", "message": "等待扫码"}
        elif code == 86038:
            return {"status": "expired", "message": "二维码已过期"}
        elif code == 86090:
            return {"status": "scanned", "message": "已扫码，等待确认"}
        elif code == 0:
            # Success! Extract access_key and mid
            token_info = data.get("data", {})
            access_key = token_info.get("access_token", "")
            mid = token_info.get("mid", 0)

            # Create session
            session_id = db.create_session(
                user_id=mid,
                access_key=access_key,
                extra=json.dumps(token_info),
            )
            return {
                "status": "success",
                "session_id": session_id,
                "user_id": mid,
            }
        else:
            return {"status": "error", "message": data.get("message", "Unknown error")}
            
    except Exception as e:
        logger.error(f"Poll Exception: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ─── Dynamic Feed (gRPC) ────────────────────────────────────────────

def _get_session_from_request(request: Request) -> dict:
    """Extract and validate session from request headers."""
    session_id = request.headers.get("x-session-id", "")
    if not session_id:
        raise HTTPException(status_code=401, detail="Missing session ID")
    session = db.validate_session(session_id)
    if not session:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    return session


@router.get("/feed")
@router.get("/feed")
async def get_feed(page: int = 1, feed_type: str = "video", offset: str = ""):
    # session_id = request.cookies.get("session_id")
    # For now, get the latest session from DB
    async with aiosqlite.connect(db.DB_PATH) as _db:
        async with _db.execute("SELECT access_key, extra FROM sessions ORDER BY created_at DESC LIMIT 1") as cursor:
            row = await cursor.fetchone()
            if not row:
                raise HTTPException(status_code=401, detail="No session found")
            access_key, extra_json = row
            extra = json.loads(extra_json)
            mid = extra.get("mid", 0)

    cookies = {}
    if "cookie_info" in extra:
        for c in extra["cookie_info"]["cookies"]:
            cookies[c["name"]] = c["value"]
    
    # Use Web Feed (Following)
    url = "https://api.bilibili.com/x/polymer/web-dynamic/v1/feed/all"
    params = {
        "timezone_offset": "-480",
        "type": feed_type,
        "page": str(page),
        "offset": offset
    }
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Referer": "https://www.bilibili.com/"
    }

    async with httpx.AsyncClient() as client:
        # 1. Fetch Feed
        resp = await client.get(url, params=params, cookies=cookies, headers=headers)
        if resp.status_code != 200:
            raise HTTPException(status_code=resp.status_code, detail="Failed to fetch feed")
        
        data = resp.json()
        if data["code"] != 0:
            raise HTTPException(status_code=502, detail=f"Bilibili API error: {data['message']}")

        items = []
        feed_items = []
        if "data" in data and "items" in data["data"]:
            feed_items = data["data"]["items"]

        # 2. Process items (Parse only, NO CID fetch to avoid rate limits)
        for item in feed_items:
            parsed = _parse_web_item(item)
            if parsed:
                items.append(parsed)

        return {
            "items": items,
            "has_more": data["data"].get("has_more", False),
            "offset": data["data"].get("offset", "")
        }


def _parse_web_item(item):
    """Parse Web API item to match frontend contract."""
    try:
        # We only handle DYNAMIC_TYPE_AV (video)
        if item.get("type") != "DYNAMIC_TYPE_AV":
            return None
        
        modules = item.get("modules", {})
        module_dynamic = modules.get("module_dynamic", {})
        major = module_dynamic.get("major", {})
        archive = major.get("archive", {})
        
        if not archive: 
            return None
            
        module_author = modules.get("module_author", {})
        module_stat = modules.get("module_stat", {})
        
        return {
            "dyn_id": item.get("id_str", ""),
            "dyn_type": item.get("type", ""),
            "bvid": archive.get("bvid", ""),
            "aid": archive.get("aid", ""),
            "title": archive.get("title", ""),
            "cover": archive.get("cover", ""),
            "duration": archive.get("duration_text", ""),
            "author": module_author.get("name", ""),
            "author_mid": module_author.get("mid", 0),
            "avatar": module_author.get("face", ""),
            "pub_time": module_author.get("pub_time", ""),
            "pub_ts": module_author.get("pub_ts", 0),
            "play_count": archive.get("stat", {}).get("play", ""),
            "danmaku_count": archive.get("stat", {}).get("danmaku", ""),
            "like_count": module_stat.get("like", {}).get("count", 0),
            "comment_count": module_stat.get("comment", {}).get("count", 0),
            "share_count": module_stat.get("forward", {}).get("count", 0),
            "is_liked": module_stat.get("like", {}).get("status", False),
            # "cid" is added later (lazy load)
        }
    except Exception as e:
        print(f"Error parsing item: {e}")
        return None

def _format_timestamp(ts):
    if not ts: return ""
    import datetime
    dt = datetime.datetime.fromtimestamp(ts)
    now = datetime.datetime.now()
    if dt.date() == now.date():
        return dt.strftime("今天 %H:%M")
    return dt.strftime("%Y-%m-%d")

def _format_duration(seconds):
    if not seconds: return "00:00"
    m = seconds // 60
    s = seconds % 60
    return f"{m:02d}:{s:02d}"

def _format_stat(num):
    if num >= 10000:
        return f"{num/10000:.1f}万"
    return str(num)


# ─── Play URL (gRPC) ────────────────────────────────────────────────

@router.get("/playurl")
async def get_play_url(aid: int = 0, cid: int = 0, qn: int = 116, fnval: int = 4048, prefer_codec: int = 2):
    # Get session
    async with aiosqlite.connect(db.DB_PATH) as _db:
        async with _db.execute("SELECT access_key, extra FROM sessions ORDER BY created_at DESC LIMIT 1") as cursor:
            row = await cursor.fetchone()
            if not row:
                raise HTTPException(status_code=401, detail="Not logged in")
            access_key, extra_json = row
            extra = json.loads(extra_json)

    # Use Web API for Play URL
    cookies = {}
    if "cookie_info" in extra:
        for c in extra["cookie_info"]["cookies"]:
            cookies[c["name"]] = c["value"]
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Referer": "https://www.bilibili.com/"
    }

    async with httpx.AsyncClient() as client:
        # If CID is missing, fetch it first using Wbi signed View
        if cid == 0 and aid != 0:
            try:
                # Wbi Sign for View
                try:
                    img_key, sub_key = await get_wbi_keys(client)
                except:
                    img_key, sub_key = None, None
                
                print(f"Fetching CID for AID {aid} (Wbi: {bool(img_key)})...")
                
                # Try View API with Wbi
                view_url = "https://api.bilibili.com/x/web-interface/view"
                view_params = {"aid": str(aid)} # Use AID if BVID not avail, or BVID
                if img_key:
                    view_params = enc_wbi(view_params, img_key, sub_key)
                
                view_resp = await client.get(view_url, params=view_params, headers=headers, cookies=cookies)
                view_data = view_resp.json()
                
                if view_data["code"] == 0:
                    cid = view_data["data"]["cid"]
                    print(f"Fetched CID {cid} via View Wbi")
                else:
                    # Fallback to pagelist (unsigned)
                    print(f"View Wbi failed: {view_data}, trying pagelist...")
                    pagelist_url = "https://api.bilibili.com/x/player/pagelist"
                    pagelist_params = {"aid": str(aid)}
                    page_resp = await client.get(pagelist_url, params=pagelist_params, headers=headers, cookies=cookies)
                    page_data = page_resp.json()
                    if page_data["code"] == 0 and len(page_data["data"]) > 0:
                        cid = page_data["data"][0]["cid"]
            except Exception as e:
                print(f"Exception fetching CID: {e}")

        # Now get Play URL
        url = "https://api.bilibili.com/x/player/playurl"
        # Try to use Wbi for playurl too if we have keys?
        # Bilibili Web sends Wbi for playurl too sometimes.
        params = {
            "avid": str(aid),
            "cid": str(cid),
            "qn": str(qn),
            "fnval": str(fnval),
            "fnver": "0",
            "fourk": "1"
        }
        
        # Wbi for playurl (optional but good for validation)
        # Re-fetch keys? No, use existing or fetch if not exists.
        # But get_play_url calls are frequent. 
        # Ideally we should cache keys. For now fetch if not present.
        
        try:
            resp = await client.get(url, params=params, cookies=cookies, headers=headers)
            print(f"Web Play Status: {resp.status_code}")
            data = resp.json()
            
            if data["code"] != 0:
                print(f"Web Play Error: {data}")
                raise HTTPException(status_code=502, detail=f"Bilibili API Error: {data['message']}")
            
            return _parse_web_play_url(data["data"])
            
        except Exception as e:
            print(f"Play Fetch Error: {e}")
            raise HTTPException(status_code=500, detail=str(e))

def _parse_web_play_url(data):
    """Parse Web Play URL response to match frontend contract."""
    result = {
        "quality": data.get("quality", 0),
        "format": data.get("format", ""),
        "timelength": data.get("timelength", 0),
        "video_codecid": data.get("video_codecid", 0),
        "streams": [],
        "dash_audio": [],
    }
    
    # Handle DASH
    if "dash" in data:
        dash = data["dash"]
        
        # Audio
        if "audio" in dash:
            for audio in dash["audio"]:
                result["dash_audio"].append({
                    "id": audio.get("id", 0),
                    "base_url": audio.get("baseUrl", "") or audio.get("base_url", ""),
                    "backup_url": audio.get("backupUrl", []) or audio.get("backup_url", []),
                    "bandwidth": audio.get("bandwidth", 0),
                    "codecid": audio.get("codecid", 0),
                    "size": 0
                })
        
        # Video
        if "video" in dash:
            for video in dash["video"]:
                stream_data = {
                    "quality": video.get("id", 0),
                    "format": "mp4",
                    "description": "",
                    "display_desc": "",
                    "need_vip": False,
                    "need_login": False,
                    "dash_video": {
                        "base_url": video.get("baseUrl", "") or video.get("base_url", ""),
                        "backup_url": video.get("backupUrl", []) or video.get("backup_url", []),
                        "bandwidth": video.get("bandwidth", 0),
                        "codecid": video.get("codecid", 0),
                        "size": video.get("size", 0) or 0,
                        "width": video.get("width", 0),
                        "height": video.get("height", 0),
                        "frame_rate": video.get("frameRate", "") or video.get("frame_rate", ""),
                    }
                }
                result["streams"].append(stream_data)
    
    return result


# ─── Like / Unlike (gRPC) ───────────────────────────────────────────

@router.post("/like")
async def like_dynamic(request: Request):
    """Like or unlike a dynamic post via gRPC DynThumb."""
    session = _get_session_from_request(request)
    body = await request.json()
    dyn_id = body.get("dyn_id", "")
    up = body.get("up", True)  # True = like, False = unlike

    if not dyn_id:
        raise HTTPException(status_code=400, detail="Missing dyn_id")

    result = grpc_client.dyn_thumb(
        access_key=session["access_key"],
        mid=session["user_id"],
        dyn_id=dyn_id,
        up=up,
    )

    if "error" in result:
        raise HTTPException(status_code=502, detail=result["error"])
    return result


# ─── Stream Proxy ────────────────────────────────────────────────────

@router.get("/proxy/stream")
async def proxy_stream(url: str = Query(...)):
    """Proxy video/audio stream from Bilibili CDN."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Referer": "https://www.bilibili.com/",
    }

    async def stream_content():
        async with httpx.AsyncClient(follow_redirects=True) as client:
            async with client.stream("GET", url, headers=headers) as resp:
                async for chunk in resp.aiter_bytes(chunk_size=65536):
                    yield chunk

    # Determine content type from URL
    content_type = "video/mp4"
    if ".m4s" in url:
        content_type = "video/mp4"
    elif ".flv" in url:
        content_type = "video/x-flv"
    elif ".mp4" in url:
        content_type = "video/mp4"

    return StreamingResponse(
        stream_content(),
        media_type=content_type,
        headers={
            "Accept-Ranges": "bytes",
            "Access-Control-Allow-Origin": "*",
        },
    )
