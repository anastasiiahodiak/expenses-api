import sqlite3
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.db import get_db
from app.schemas import Expense, ExpenseIn

router = APIRouter(prefix="/expenses", tags=["expenses"])

SELECT_EXPENSE = """
    SELECT e.*, c.name AS category_name
    FROM expenses e JOIN categories c ON c.id = e.category_id
"""


def get_or_404(db: sqlite3.Connection, expense_id: int) -> dict:
    row = db.execute(SELECT_EXPENSE + " WHERE e.id = ?", (expense_id,)).fetchone()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Expense not found")
    return dict(row)


def check_category(db: sqlite3.Connection, category_id: int) -> None:
    if db.execute("SELECT 1 FROM categories WHERE id = ?", (category_id,)).fetchone() is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Category does not exist")


@router.get("", response_model=list[Expense])
def list_expenses(
    category_id: int | None = Query(default=None, description="Фільтр за категорією"),
    date_from: date | None = Query(default=None, description="Від дати (включно)"),
    date_to: date | None = Query(default=None, description="До дати (включно)"),
    db: sqlite3.Connection = Depends(get_db),
):
    """Список витрат з фільтрами за категорією і періодом."""
    conditions, params = [], []
    if category_id is not None:
        conditions.append("e.category_id = ?")
        params.append(category_id)
    if date_from is not None:
        conditions.append("e.spent_on >= ?")
        params.append(date_from.isoformat())
    if date_to is not None:
        conditions.append("e.spent_on <= ?")
        params.append(date_to.isoformat())
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    rows = db.execute(SELECT_EXPENSE + where + " ORDER BY e.spent_on DESC, e.id DESC", params).fetchall()
    return [dict(r) for r in rows]


@router.get("/{expense_id}", response_model=Expense)
def get_expense(expense_id: int, db: sqlite3.Connection = Depends(get_db)):
    """Одна витрата за id."""
    return get_or_404(db, expense_id)


@router.post("", response_model=Expense, status_code=status.HTTP_201_CREATED)
def create_expense(data: ExpenseIn, db: sqlite3.Connection = Depends(get_db)):
    """Додати витрату (сума в гривнях)."""
    check_category(db, data.category_id)
    cur = db.execute(
        "INSERT INTO expenses (amount, description, category_id, spent_on) VALUES (?, ?, ?, ?)",
        (data.amount, data.description, data.category_id, data.spent_on.isoformat()),
    )
    db.commit()
    return get_or_404(db, cur.lastrowid)


@router.put("/{expense_id}", response_model=Expense)
def update_expense(expense_id: int, data: ExpenseIn, db: sqlite3.Connection = Depends(get_db)):
    """Змінити витрату."""
    get_or_404(db, expense_id)
    check_category(db, data.category_id)
    db.execute(
        "UPDATE expenses SET amount = ?, description = ?, category_id = ?, spent_on = ? WHERE id = ?",
        (data.amount, data.description, data.category_id, data.spent_on.isoformat(), expense_id),
    )
    db.commit()
    return get_or_404(db, expense_id)


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(expense_id: int, db: sqlite3.Connection = Depends(get_db)):
    """Видалити витрату."""
    get_or_404(db, expense_id)
    db.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    db.commit()
