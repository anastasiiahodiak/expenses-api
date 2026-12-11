import sqlite3

from fastapi import APIRouter, Depends, HTTPException, status

from app.db import get_db
from app.schemas import Category, CategoryIn

router = APIRouter(prefix="/categories", tags=["categories"])


def get_or_404(db: sqlite3.Connection, category_id: int) -> sqlite3.Row:
    row = db.execute("SELECT * FROM categories WHERE id = ?", (category_id,)).fetchone()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Category not found")
    return row


@router.get("", response_model=list[Category])
def list_categories(db: sqlite3.Connection = Depends(get_db)):
    """Список усіх категорій."""
    rows = db.execute("SELECT * FROM categories ORDER BY name").fetchall()
    return [dict(r) for r in rows]


@router.post("", response_model=Category, status_code=status.HTTP_201_CREATED)
def create_category(data: CategoryIn, db: sqlite3.Connection = Depends(get_db)):
    """Створити категорію. Назва має бути унікальною."""
    try:
        cur = db.execute(
            "INSERT INTO categories (name, description) VALUES (?, ?)",
            (data.name, data.description),
        )
        db.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Category with this name already exists")
    return dict(get_or_404(db, cur.lastrowid))


@router.put("/{category_id}", response_model=Category)
def update_category(category_id: int, data: CategoryIn, db: sqlite3.Connection = Depends(get_db)):
    """Змінити назву або опис категорії."""
    get_or_404(db, category_id)
    try:
        db.execute(
            "UPDATE categories SET name = ?, description = ? WHERE id = ?",
            (data.name, data.description, category_id),
        )
        db.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Category with this name already exists")
    return dict(get_or_404(db, category_id))


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(category_id: int, db: sqlite3.Connection = Depends(get_db)):
    """Видалити категорію. Не можна видалити категорію, в якій є витрати."""
    get_or_404(db, category_id)
    try:
        db.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        db.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Category has expenses, delete them first")
