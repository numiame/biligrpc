"""
Session management router.
"""
from fastapi import APIRouter, HTTPException

from .. import database as db

router = APIRouter(prefix="/api/session", tags=["session"])


@router.get("/{session_id}/validate")
async def validate_session(session_id: str):
    """Validate a session and return user info."""
    session = db.validate_session(session_id)
    if not session:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    return {
        "valid": True,
        "user_id": session["user_id"],
        "session_id": session["session_id"],
    }


@router.delete("/{session_id}")
async def delete_session(session_id: str):
    """Delete / logout a session."""
    db.delete_session(session_id)
    return {"success": True}
