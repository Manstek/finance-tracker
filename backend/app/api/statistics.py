from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.operations import operation_period
from app.core.db import get_db
from app.models import Category, Transaction, User

router = APIRouter(prefix="/statistics", tags=["Statistics"])


class CategoryAmount(BaseModel):
    category_id: int | None
    name: str
    amount: str
    percent: float


class CategoryStatistics(BaseModel):
    type: Literal["income", "expense"]
    total: str
    items: list[CategoryAmount]


@router.get("/categories", response_model=CategoryStatistics)
def category_statistics(
    period: Annotated[tuple[date | None, date | None], Depends(operation_period)],
    type: Literal["income", "expense"] = "expense",
    user: User = Depends(get_current_user), db: Session = Depends(get_db),
) -> CategoryStatistics:
    date_from, date_to = period
    filters = [Transaction.user_id == user.id, Transaction.type == type]
    if date_from is not None:
        filters.append(Transaction.date >= date_from)
    if date_to is not None:
        filters.append(Transaction.date <= date_to)
    amount = func.sum(Transaction.amount).label("amount")
    rows = db.execute(
        select(Transaction.category_id, Category.name, amount)
        .outerjoin(Category, Transaction.category_id == Category.id)
        .where(*filters)
        .group_by(Transaction.category_id, Category.name)
        .order_by(amount.desc(), Transaction.category_id.asc().nulls_last())
    ).all()
    total = sum((row.amount for row in rows), Decimal("0"))
    return CategoryStatistics(
        type=type, total=f"{total:.2f}",
        items=[
            CategoryAmount(
                category_id=row.category_id,
                name=row.name if row.name is not None else "Без категории",
                amount=f"{row.amount:.2f}",
                percent=float((row.amount * 100 / total).quantize(Decimal("0.01"))),
            )
            for row in rows
        ],
    )
