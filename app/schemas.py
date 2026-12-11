from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class CategoryIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=50, examples=["Продукти"])
    description: str | None = Field(default=None, max_length=200, examples=["Супермаркети, ринок"])


class Category(CategoryIn):
    id: int
    created_at: str


class ExpenseIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    amount: float = Field(gt=0, le=10_000_000, examples=[250.5])
    description: str | None = Field(default=None, max_length=200, examples=["Сільпо"])
    category_id: int = Field(examples=[1])
    spent_on: date = Field(default_factory=date.today, examples=["2026-12-11"])


class Expense(ExpenseIn):
    id: int
    category_name: str
    created_at: str
