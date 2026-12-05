from fastapi import APIRouter, Depends

from app.schemas.cart_schemas import (
    AddToCartRequest,
    CartBase,
    CheckoutResponse,
    OrderResponse,
    UpdateQuantityRequest,
)
from app.schemas.user_schemas import UserResponse
from app.services.cart_service import Cart_Service
from app.services.user_service import UserServices

cart_router = APIRouter()

# All routes resolve the caller from their JWT, so no user_id path param.
CurrentUser = Depends(UserServices.get_current_user)


@cart_router.get("/cart", response_model=CartBase)
def get_user_cart(user: UserResponse = CurrentUser):
    """Retrieve the cart for the logged-in user."""
    return Cart_Service.get_cart(user)


@cart_router.post("/cart", response_model=CartBase)
def add_to_user_cart(
    body: AddToCartRequest,
    user: UserResponse = CurrentUser,
):
    """Add an item to the logged-in user's cart."""
    return Cart_Service.add_item(user, body.product_id, body.size_id, body.quantity)


@cart_router.get("/cart/price", response_model=dict)
def get_cart_price(user: UserResponse = CurrentUser):
    """Return subtotal, tax and total for the logged-in user's cart."""
    return Cart_Service.get_price(user)


@cart_router.put("/cart/{cart_item_id}", response_model=CartBase)
def modify_cart_item_quantity(
    cart_item_id: int,
    body: UpdateQuantityRequest,
    user: UserResponse = CurrentUser,
):
    """Set the quantity of a cart line; 0 removes it."""
    return Cart_Service.update_quantity(user, cart_item_id, body.quantity)


@cart_router.delete("/cart/{cart_item_id}", response_model=CartBase)
def remove_from_user_cart(cart_item_id: int, user: UserResponse = CurrentUser):
    """Remove an item from the logged-in user's cart."""
    return Cart_Service.remove_item(user, cart_item_id)


@cart_router.post("/checkout", response_model=CheckoutResponse)
def checkout(user: UserResponse = CurrentUser):
    """Turn the cart into an order and decrement stock."""
    return Cart_Service.checkout(user)


@cart_router.get("/orders", response_model=list[OrderResponse])
def get_order_history(user: UserResponse = CurrentUser):
    """Return the logged-in user's orders, newest first."""
    return Cart_Service.get_orders(user)
