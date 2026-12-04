from datetime import UTC, datetime

from pydantic import BaseModel, Field, validator


class CategoryBase(BaseModel):
    name: str = Field(..., json_schema_extra={"example": "Electronics"})


class ProductSizeBase(BaseModel):
    size: str = Field(..., json_schema_extra={"example": "Medium"})
    stock_quantity: int = Field(
        ...,
        description="The quantity of this size in stock",
        json_schema_extra={"example": 100},
    )


class ProductBase(BaseModel):
    slug: str = Field(..., json_schema_extra={"example": "unique-product-slug-1234"})
    product_type: str = Field(..., json_schema_extra={"example": "Accessory"})
    product_name: str = Field(..., json_schema_extra={"example": "Stylish Sunglasses"})
    price: float = Field(..., gt=0, json_schema_extra={"example": 19.99})
    blurb: str | None = Field(
        None, json_schema_extra={"example": "A short description of the product"}
    )
    description: str | None = Field(
        None, json_schema_extra={"example": "A detailed description of the product"}
    )
    image_url: str | None = Field(
        None, json_schema_extra={"example": "http://example.com/image.png"}
    )
    color: str | None = Field(None, json_schema_extra={"example": "Blue"})
    fit: str | None = Field(None, json_schema_extra={"example": "Slim"})
    sale_price: float | None = Field(..., gt=0, json_schema_extra={"example": 9.99})


class ProductCreate(ProductBase):
    # Here we do not include relationships, assuming that only base product data is needed for creation
    pass


class ProductUpdate(ProductBase):
    price: float | None = Field(  # type: ignore[assignment]
        None, gt=0, json_schema_extra={"example": 19.99}
    )

    @validator("price")
    def check_price(cls, v):
        if v is not None and v <= 0:
            raise ValueError("Price must be greater than zero.")
        return v


class CategoryResponse(CategoryBase):
    id: int = Field(..., json_schema_extra={"example": 1})


class ProductSizeResponse(ProductSizeBase):
    size_id: int = Field(..., json_schema_extra={"example": 1})


class ProductResponse(ProductBase):
    id: int = Field(..., json_schema_extra={"example": 1})
    created_at: datetime = Field(
        ..., json_schema_extra={"example": datetime.now(UTC).isoformat()}
    )
    # Relationships — the Response variants, so id and size_id survive serialization
    categories: list[CategoryResponse] = []
    sizes: list[ProductSizeResponse] = []


class ProductListResponse(BaseModel):
    products: list[ProductResponse]
