from pydantic import BaseModel, Field
from typing import List, Optional


class CartItemBase(BaseModel):
    id: int = Field(..., description="The ID of the cart line", example=1)
    product_id: int = Field(..., description="The ID of the product", example=2)
    slug: str = Field(..., description="The product slug", example="classic-oxford-shirt")
    product_name: str = Field(..., description="The product name", example="Classic Oxford Shirt")
    image_url: Optional[str] = Field(
        None, description="Product image URL", example="https://picsum.photos/seed/classic-oxford-shirt/600/400"
    )
    size_id: int = Field(..., description="The ID of the chosen size row", example=112)
    size: str = Field(..., description="The size of the product", example="M")
    quantity: int = Field(..., gt=0, description="The quantity in the cart", example=1)
    price: float = Field(..., gt=0, description="Unit price at the time of addition", example=19.99)
    line_total: float = Field(..., ge=0, description="price * quantity", example=19.99)
    stock_quantity: int = Field(
        ..., ge=0, description="Units still available for this size", example=20
    )


class CartBase(BaseModel):
    id: int = Field(..., description="The ID of the cart", example=1)
    user_id: str = Field(
        ...,
        description="The UUID of the user associated with this cart",
        example="123e4567-e89b-12d3-a456-426614174000",
    )
    items: List[CartItemBase] = Field(default_factory=list, description="List of items in the cart")
    subtotal: float = Field(default=0.0, ge=0, description="Sum of line totals")
    total: float = Field(default=0.0, ge=0, description="Subtotal including tax")


class AddToCartRequest(BaseModel):
    product_id: int = Field(..., description="The ID of the product", example=49)
    size_id: int = Field(..., description="The ID of the size row from product_sizes", example=112)
    quantity: int = Field(1, gt=0, description="How many to add", example=1)


class UpdateQuantityRequest(BaseModel):
    quantity: int = Field(..., ge=0, description="New quantity; 0 removes the line", example=2)


class CheckoutResponse(BaseModel):
    order_id: int = Field(..., example=31)
    item_count: int = Field(..., example=3)
    total: float = Field(..., example=157.5)
