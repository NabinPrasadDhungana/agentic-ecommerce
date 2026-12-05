from datetime import UTC, datetime

from fastapi import HTTPException

from app.db import get_db_session
from app.models.sqlalchemy import (
    Cart,
    Cart_Item,
    Order,
    OrderItem,
    Product,
    ProductSize,
    User,
)
from app.schemas.cart_schemas import (
    CartBase,
    CartItemBase,
    CheckoutResponse,
    OrderItemResponse,
    OrderResponse,
)

# Matches the 7% the cart drawer already displays.
TAX_RATE = 0.07

db = get_db_session()


def _line(item: Cart_Item) -> CartItemBase:
    product = item.product
    size = item.product_size
    return CartItemBase(
        id=item.id,
        product_id=item.product_id,
        slug=product.slug,
        product_name=product.product_name,
        image_url=product.image_url,
        size_id=item.product_size_id,
        size=size.size,
        quantity=item.quantity,
        price=item.price,
        line_total=round(item.price * item.quantity, 2),
        stock_quantity=size.stock_quantity,
    )


def _to_response(cart: Cart) -> CartBase:
    items = [_line(i) for i in cart.items]
    subtotal = round(sum(i.line_total for i in items), 2)
    return CartBase(
        id=cart.id,
        user_id=str(cart.user_id),
        items=items,
        subtotal=subtotal,
        total=round(subtotal * (1 + TAX_RATE), 2),
    )


def _resolve(user) -> User:
    """Accept either the ORM User or the UserResponse returned by the JWT guard."""
    if isinstance(user, User):
        return user
    found = db.query(User).filter(User.uuid == user.id).first()
    if found is None:
        raise HTTPException(status_code=401, detail="Invalid token")
    return found


def _get_or_create_cart(user: User) -> Cart:
    cart = db.query(Cart).filter(Cart.user_id == user.uuid).first()
    if cart is None:
        cart = Cart(user=user)
        db.add(cart)
        db.commit()
        db.refresh(cart)
    return cart


class Cart_Service:
    @staticmethod
    def get_cart(user) -> CartBase:
        return _to_response(_get_or_create_cart(_resolve(user)))

    @staticmethod
    def add_item(user, product_id: int, size_id: int, quantity: int) -> CartBase:
        user = _resolve(user)
        product = db.query(Product).filter(Product.id == product_id).first()
        if product is None:
            raise HTTPException(status_code=404, detail="Product not found")

        size = (
            db.query(ProductSize)
            .filter(
                ProductSize.size_id == size_id, ProductSize.product_id == product_id
            )
            .first()
        )
        if size is None:
            raise HTTPException(
                status_code=404, detail="Size not available for this product"
            )

        cart = _get_or_create_cart(user)
        existing = (
            db.query(Cart_Item)
            .filter(
                Cart_Item.cart_id == cart.id,
                Cart_Item.product_id == product_id,
                Cart_Item.product_size_id == size_id,
            )
            .first()
        )

        requested = quantity + (existing.quantity if existing else 0)
        if requested > size.stock_quantity:
            raise HTTPException(
                status_code=400,
                detail=f"Only {size.stock_quantity} left in size {size.size}",
            )

        if existing:
            existing.quantity = requested
        else:
            db.add(
                Cart_Item(
                    cart_id=cart.id,
                    product_id=product_id,
                    product_size_id=size_id,
                    quantity=quantity,
                    price=product.sale_price or product.price,
                )
            )
        db.commit()
        return Cart_Service.get_cart(user)

    @staticmethod
    def update_quantity(user, cart_item_id: int, quantity: int) -> CartBase:
        cart = _get_or_create_cart(_resolve(user))
        item = (
            db.query(Cart_Item)
            .filter(Cart_Item.id == cart_item_id, Cart_Item.cart_id == cart.id)
            .first()
        )
        if item is None:
            raise HTTPException(status_code=404, detail="Cart item not found")

        if quantity == 0:
            db.delete(item)
            db.commit()
            return Cart_Service.get_cart(user)

        if quantity > item.product_size.stock_quantity:
            raise HTTPException(
                status_code=400,
                detail=f"Only {item.product_size.stock_quantity} left in size {item.product_size.size}",
            )

        item.quantity = quantity
        db.commit()
        return Cart_Service.get_cart(user)

    @staticmethod
    def remove_item(user, cart_item_id: int) -> CartBase:
        cart = _get_or_create_cart(_resolve(user))
        item = (
            db.query(Cart_Item)
            .filter(Cart_Item.id == cart_item_id, Cart_Item.cart_id == cart.id)
            .first()
        )
        if item is None:
            raise HTTPException(status_code=404, detail="Cart item not found")
        db.delete(item)
        db.commit()
        return Cart_Service.get_cart(user)

    @staticmethod
    def get_price(user) -> dict:
        cart = _get_or_create_cart(_resolve(user))
        response = _to_response(cart)
        return {
            "subtotal": response.subtotal,
            "tax": round(response.total - response.subtotal, 2),
            "total": response.total,
            "item_count": sum(i.quantity for i in response.items),
        }

    @staticmethod
    def checkout(user) -> CheckoutResponse:
        user = _resolve(user)
        cart = _get_or_create_cart(user)
        items: list[Cart_Item] = list(cart.items)
        if not items:
            raise HTTPException(status_code=400, detail="Your cart is empty")

        # Re-check stock in the same transaction we write the order in.
        for item in items:
            if item.quantity > item.product_size.stock_quantity:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Not enough stock for {item.product.product_name} "
                        f"(size {item.product_size.size})"
                    ),
                )

        response = _to_response(cart)
        order = Order(user_id=user.uuid)
        db.add(order)
        db.flush()

        for item in items:
            db.add(
                OrderItem(
                    order_id=order.id,
                    product_id=item.product_id,
                    quantity=item.quantity,
                )
            )
            item.product_size.stock_quantity -= item.quantity
            db.delete(item)

        db.commit()
        return CheckoutResponse(
            order_id=order.id,
            item_count=sum(i.quantity for i in items),
            total=response.total,
        )

    @staticmethod
    def get_orders(user) -> list[OrderResponse]:
        user = _resolve(user)
        orders = (
            db.query(Order)
            .filter(Order.user_id == user.uuid)
            .order_by(Order.created_at.desc())
            .limit(50)
            .all()
        )
        result = []
        for order in orders:
            items = []
            for oi in order.items:
                product = oi.product
                # OrderItem stores no unit price, so totals use current prices.
                unit = (
                    float(product.sale_price)
                    if product.sale_price is not None
                    else float(product.price)
                )
                items.append(
                    OrderItemResponse(
                        product_id=oi.product_id,
                        slug=product.slug,
                        product_name=product.product_name,
                        image_url=product.image_url,
                        quantity=oi.quantity,
                        unit_price=unit,
                        line_total=round(unit * oi.quantity, 2),
                    )
                )
            result.append(
                OrderResponse(
                    id=order.id,
                    created_at=order.created_at or datetime.now(UTC),
                    item_count=sum(i.quantity for i in items),
                    total=round(sum(i.line_total for i in items), 2),
                    items=items,
                )
            )
        return result
