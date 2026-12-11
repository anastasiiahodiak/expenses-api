from pydantic import BaseModel, ConfigDict, Field


class CategoryIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=50, examples=["Продукти"])
    description: str | None = Field(default=None, max_length=200, examples=["Супермаркети, ринок"])


class Category(CategoryIn):
    id: int
    created_at: str
