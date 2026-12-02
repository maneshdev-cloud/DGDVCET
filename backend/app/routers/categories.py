from datetime import datetime, timezone
from typing import Optional
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from app.db.mongo import get_db
from app.dependencies import get_current_user

router = APIRouter(prefix="/api/categories", tags=["Categories"])


class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    color: Optional[str] = Field(default=None, max_length=20)


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=80)
    color: Optional[str] = Field(default=None, max_length=20)


def serialize_category(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "name": doc["name"],
        "color": doc.get("color"),
        "owner_id": doc["owner_id"],
        "created_at": doc["created_at"],
    }


@router.get("")
async def list_categories(current_user: dict = Depends(get_current_user)):
    db = get_db()
    cursor = db.categories.find({"owner_id": current_user["id"]}).sort("created_at", -1)
    docs = await cursor.to_list(length=200)
    return [serialize_category(d) for d in docs]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_category(payload: CategoryCreate, current_user: dict = Depends(get_current_user)):
    db = get_db()
    now = datetime.now(timezone.utc)
    doc = {**payload.model_dump(), "owner_id": current_user["id"], "created_at": now}
    res = await db.categories.insert_one(doc)
    doc["_id"] = res.inserted_id
    return serialize_category(doc)


@router.patch("/{category_id}")
async def update_category(category_id: str, payload: CategoryUpdate, current_user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(category_id):
        raise HTTPException(status_code=400, detail="Invalid category ID.")
    updates = {k: v for k, v in payload.model_dump(exclude_unset=True).items()}
    if not updates:
        raise HTTPException(status_code=400, detail="No fields provided for update.")
    db = get_db()
    doc = await db.categories.find_one_and_update(
        {"_id": ObjectId(category_id), "owner_id": current_user["id"]},
        {"$set": updates},
        return_document=True,
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Category not found.")
    return serialize_category(doc)


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(category_id: str, current_user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(category_id):
        raise HTTPException(status_code=400, detail="Invalid category ID.")
    db = get_db()
    res = await db.categories.delete_one({"_id": ObjectId(category_id), "owner_id": current_user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Category not found.")