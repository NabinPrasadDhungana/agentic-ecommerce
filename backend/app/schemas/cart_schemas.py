from datetime import datetime

from pydantic import BaseModel, Field


class CartItemBase(BaseModel):
    id: int = Field(
        ..., description="The ID of the cart line", json_schema_extra={"example": 1}
    )
    product_id: int = Field(
        ..., description="The ID of the product", json_schema_extra={"example": 2}
    )
    slug: str = Field(
        ...,
        description="The product slug",
        json_schema_extra={"example": "classic-oxford-shirt"},
    )
    product_name: str = Field(
        ...,
        description="The product name",
        json_schema_extra={"example": "Classic Oxford Shirt"},
    )
    image_url: str | None = Field(
        None,
        description="Product image URL",
        json_schema_extra={
            "example": "https://picsum.photos/seed/classic-oxford-shirt/600/400"
        },
    )
    size_id: int = Field(
        ...,
        description="The ID of the chosen size row",
        json_schema_extra={"example": 112},
    )
    size: str = Field(
        ..., description="The size of the product", json_schema_extra={"example": "M"}
    )
    quantity: int = Field(
        ...,
        gt=0,
        description="The quantity in the cart",
        json_schema_extra={"example": 1},
    )
    price: float = Field(
        ...,
        gt=0,
        description="Unit price at the time of addition",
        json_schema_extra={"example": 19.99},
    )
    line_total: float = Field(
        ..., ge=0, description="price * quantity", json_schema_extra={"example": 19.99}
    )
    stock_quantity: int = Field(
        ...,
        ge=0,
        description="Units still available for this size",
        json_schema_extra={"example": 20},
    )


class CartBase(BaseModel):
    id: int = Field(
        ..., description="The ID of the cart", json_schema_extra={"example": 1}
    )
    user_id: str = Field(
        ...,
        description="The UUID of the user associated with this cart",
        json_schema_extra={"example": "123e4567-e89b-12d3-a456-426614174000"},
    )
    items: list[CartItemBase] = Field(
        default_factory=list, description="List of items in the cart"
    )
    subtotal: float = Field(default=0.0, ge=0, description="Sum of line totals")
    total: float = Field(default=0.0, ge=0, description="Subtotal including tax")


class AddToCartRequest(BaseModel):
    product_id: int = Field(
        ..., description="The ID of the product", json_schema_extra={"example": 49}
    )
    size_id: int = Field(
        ...,
        description="The ID of the size row from product_sizes",
        json_schema_extra={"example": 112},
    )
    quantity: int = Field(
        1, gt=0, description="How many to add", json_schema_extra={"example": 1}
    )


class UpdateQuantityRequest(BaseModel):
    quantity: int = Field(
        ...,
        ge=0,
        description="New quantity; 0 removes the line",
        json_schema_extra={"example": 2},
    )


class CheckoutResponse(BaseModel):
    order_id: int = Field(..., json_schema_extra={"example": 31})
    item_count: int = Field(..., json_schema_extra={"example": 3})
    total: float = Field(..., json_schema_extra={"example": 157.5})


class OrderItemResponse(BaseModel):
    product_id: int = Field(..., json_schema_extra={"example": 49})
    slug: str | None = Field(None, json_schema_extra={"example": "slim-fit-chinos"})
    product_name: str = Field(..., json_schema_extra={"example": "Slim Fit Chinos"})
    image_url: str | None = Field(
        None, json_schema_extra={"example": "https://picsum.photos/seed/x/600/400"}
    )
    quantity: int = Field(..., gt=0, json_schema_extra={"example": 2})
    unit_price: float = Field(..., gt=0, json_schema_extra={"example": 29.99})
    line_total: float = Field(..., ge=0, json_schema_extra={"example": 59.98})


class OrderResponse(BaseModel):
    id: int = Field(..., json_schema_extra={"example": 31})
    created_at: datetime = Field(
        ..., json_schema_extra={"example": "2026-12-05T10:30:00Z"}
    )
    item_count: int = Field(..., ge=0, json_schema_extra={"example": 3})
    total: float = Field(..., ge=0, json_schema_extra={"example": 157.5})
    items: list[OrderItemResponse] = Field(default_factory=list)
