from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.db import get_db
from app.models import Category, User
from app.schemas.common import DatabaseId, DatabaseText

router = APIRouter(prefix="/categories", tags=["Categories"])


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class CategoryInput(BaseModel):
    name: DatabaseText = Field(min_length=1, max_length=100)

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, name):
        if not isinstance(name, str):
            return name
        name = name.strip()
        if not name:
            raise ValueError("Название категории не должно быть пустым")
        return name


@router.get("", response_model=list[CategoryOut])
def list_categories(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[Category]:
    return list(db.scalars(select(Category).where(Category.user_id == user.id).order_by(Category.name)))


@router.post("", response_model=CategoryOut, status_code=201)
def create_category(
    payload: CategoryInput,
    user: User = Depends(get_current_user), db: Session = Depends(get_db),
) -> Category:
    category = Category(user_id=user.id, name=payload.name)
    db.add(category)
    db.commit()
    return category


@router.patch("/{category_id}", response_model=CategoryOut)
def rename_category(
    category_id: DatabaseId, payload: CategoryInput,
    user: User = Depends(get_current_user), db: Session = Depends(get_db),
) -> Category:
    category = db.scalar(select(Category).where(Category.id == category_id, Category.user_id == user.id))
    if category is None:
        raise HTTPException(404, "Категория не найдена")
    category.name = payload.name
    db.commit()
    return category


@router.delete("/{category_id}", status_code=204)
def delete_category(
    category_id: DatabaseId,
    user: User = Depends(get_current_user), db: Session = Depends(get_db),
) -> None:
    # PostgreSQL applies ON DELETE SET NULL to all related operations atomically.
    result = db.execute(delete(Category).where(Category.id == category_id, Category.user_id == user.id))
    if not result.rowcount:
        raise HTTPException(404, "Категория не найдена")
    db.commit()
