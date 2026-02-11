"""
Favorites and history router.
"""
from fastapi import APIRouter, Request, HTTPException

from .. import database as db

router = APIRouter(prefix="/api", tags=["favorites"])


def _get_session_id(request: Request) -> str:
    session_id = request.headers.get("x-session-id", "")
    if not session_id:
        raise HTTPException(status_code=401, detail="Missing session ID")
    s = db.validate_session(session_id)
    if not s:
        raise HTTPException(status_code=401, detail="Invalid session")
    return session_id


# ─── Favorites ───────────────────────────────────────────────────────

@router.get("/favorites")
async def get_favorites(request: Request):
    session_id = _get_session_id(request)
    return db.get_favorites(session_id)


@router.post("/favorites")
async def add_favorite(request: Request):
    session_id = _get_session_id(request)
    body = await request.json()
    ok = db.add_favorite(
        session_id=session_id,
        bvid=body.get("bvid", ""),
        aid=body.get("aid", 0),
        cid=body.get("cid", 0),
        title=body.get("title", ""),
        cover=body.get("cover", ""),
        author=body.get("author", ""),
        avatar=body.get("avatar", ""),
    )
    if not ok:
        raise HTTPException(status_code=500, detail="Failed to add favorite")
    return {"success": True}


@router.delete("/favorites/{bvid}")
async def remove_favorite(request: Request, bvid: str):
    session_id = _get_session_id(request)
    ok = db.remove_favorite(session_id, bvid)
    return {"success": ok}


@router.get("/favorites/check/{bvid}")
async def check_favorite(request: Request, bvid: str):
    session_id = _get_session_id(request)
    return {"is_favorite": db.is_favorite(session_id, bvid)}


# ─── History ─────────────────────────────────────────────────────────

@router.get("/history")
async def get_history(request: Request, limit: int = 50):
    session_id = _get_session_id(request)
    return db.get_history(session_id, limit)


@router.post("/history")
async def add_history(request: Request):
    session_id = _get_session_id(request)
    body = await request.json()
    db.add_history(
        session_id=session_id,
        bvid=body.get("bvid", ""),
        title=body.get("title", ""),
        cover=body.get("cover", ""),
        author=body.get("author", ""),
        avatar=body.get("avatar", ""),
    )
    return {"success": True}
