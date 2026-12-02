from bson import ObjectId
from fastapi import Cookie, HTTPException, status
from app.db.mongo import get_db
from app.services.auth_service import decode_access_token


async def get_current_user(access_token: str | None = Cookie(default=None)) -> dict:
    if not access_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    user_id = decode_access_token(access_token)
    if not user_id or not ObjectId.is_valid(user_id):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session.",
        )

    db = get_db()
    user = await db.users.find_one({"_id": ObjectId(user_id)})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found.",
        )

    full_name = user.get("full_name") or user.get("name", "")
    return {
        "id": str(user["_id"]),
        "full_name": full_name,
        "name": full_name,
        "email": user["email"],
        "created_at": user.get("created_at"),
    }