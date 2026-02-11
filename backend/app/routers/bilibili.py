"""
Bilibili API router.
Handles: QR login (REST), feed (gRPC), play URL (gRPC), like (gRPC), stream proxy.
"""
import json
import re
from urllib.parse import urlparse, parse_qs

import httpx
from fastapi import APIRouter, Request, Response, HTTPException, Query
from fastapi.responses import StreamingResponse

from ..grpc_client import grpc_client
from .. import database as db

router = APIRouter(prefix="/api/bilibili", tags=["bilibili"])

# ─── QR Login (REST — no gRPC equivalent) ───────────────────────────

QR_GENERATE_URL = "https://passport.bilibili.com/x/passport-tv-login/qrcode/auth_code"
QR_POLL_URL = "https://passport.bilibili.com/x/passport-tv-login/qrcode/poll"

# TV client credentials (for access_key based login)
TV_APP_KEY = "4409e2ce8ffd12b8"
TV_APP_SEC = "59b43e04ad6965f34319062b478f83dd"

import hashlib

def _sign_params(params: dict) -> dict:
    """Sign request parameters with app secret."""
    params["appkey"] = TV_APP_KEY
    params["ts"] = str(int(__import__("time").time()))
    sorted_params = sorted(params.items())
    query = "&".join(f"{k}={v}" for k, v in sorted_params)
    sign = hashlib.md5((query + TV_APP_SEC).encode()).hexdigest()
    params["sign"] = sign
    return params


@router.get("/login/qrcode")
async def get_qr_code():
    """Generate QR code for TV login (returns access_key on success)."""
    params = _sign_params({
        "local_id": "0",
        "mobi_app": "android_tv_yst",
        "platform": "android",
    })

    async with httpx.AsyncClient() as client:
        resp = await client.post(QR_GENERATE_URL, data=params,
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
        data = resp.json()

    if data.get("code") != 0:
        raise HTTPException(status_code=500, detail=data.get("message", "QR code generation failed"))

    return {
        "url": data["data"]["url"],
        "auth_code": data["data"]["auth_code"],
    }


@router.get("/login/poll")
async def poll_qr_code(auth_code: str = Query(...)):
    """Poll QR code login status. Returns session_id on success."""
    params = _sign_params({
        "auth_code": auth_code,
        "local_id": "0",
        "mobi_app": "android_tv_yst",
        "platform": "android",
    })

    async with httpx.AsyncClient() as client:
        resp = await client.post(QR_POLL_URL, data=params,
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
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
async def get_feed(request: Request, offset: str = "", page: int = 1,
                   feed_type: str = "video"):
    """Get dynamic feed via gRPC."""
    session = _get_session_from_request(request)

    if feed_type == "all":
        result = grpc_client.dyn_all(
            access_key=session["access_key"],
            mid=session["user_id"],
            offset=offset,
            page=page,
        )
    else:
        result = grpc_client.dyn_video(
            access_key=session["access_key"],
            mid=session["user_id"],
            offset=offset,
            page=page,
        )

    if "error" in result:
        raise HTTPException(status_code=502, detail=result["error"])
    return result


# ─── Play URL (gRPC) ────────────────────────────────────────────────

@router.get("/playurl")
async def get_play_url(request: Request,
                       aid: int = 0, cid: int = 0,
                       qn: int = 116, fnval: int = 4048,
                       prefer_codec: int = 2):
    """Get video play URL via gRPC PlayView."""
    session = _get_session_from_request(request)

    result = grpc_client.play_view(
        access_key=session["access_key"],
        mid=session["user_id"],
        aid=aid, cid=cid,
        qn=qn, fnval=fnval,
        prefer_codec=prefer_codec,
    )

    if "error" in result:
        raise HTTPException(status_code=502, detail=result["error"])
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
