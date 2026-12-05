import uuid

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool
from sqlalchemy import func, or_

from app.agent.rag import policy_rag_store
from app.db import get_db_session
from app.models.sqlalchemy import (
    Cart,
    Cart_Item,
    Category,
    Order,
    OrderItem,
    Product,
    ProductSize,
    User,
)


def _resolve_user(db, config: RunnableConfig) -> User | None:
    cfg = config.get("configurable", {})
    raw_id = cfg.get("user_id")
    if not raw_id or raw_id == "guest":
        return None
    # Allow passing either a UUID string or an email address
    if "@" in str(raw_id):
        return db.query(User).filter(User.email == str(raw_id)).first()
    try:
        uid = uuid.UUID(str(raw_id))
        return db.query(User).filter(User.uuid == uid).first()
    except ValueError:
        return None


def _effective_price(product: Product) -> float:
    return (
        float(product.sale_price)
        if product.sale_price is not None
        else float(product.price)
    )


# Customer tools below
@tool
def search_products(
    query: str = "",
    category: str = "",
    max_price: float | None = None,
    color: str = "",
) -> str:
    """Search the store catalog by keyword, category name, max price, or color. Returns matching products with IDs, prices, and available sizes."""
    db = get_db_session()
    try:
        q = db.query(Product)
        if query:
            pattern = f"%{query.strip()}%"
            q = q.filter(
                or_(
                    Product.product_name.ilike(pattern),
                    Product.product_type.ilike(pattern),
                    Product.blurb.ilike(pattern),
                    Product.description.ilike(pattern),
                )
            )
        if category:
            q = q.join(Product.categories).filter(
                Category.name.ilike(f"%{category.strip()}%")
            )
        if color:
            q = q.filter(Product.color.ilike(f"%{color.strip()}%"))
        if max_price is not None:
            q = q.filter(func.coalesce(Product.sale_price, Product.price) <= max_price)

        products = q.limit(10).all()
        if not products:
            return "No products found matching those criteria."

        lines = []
        for p in products:
            price = _effective_price(p)
            price_str = f"${price:.2f}" + (
                f" (sale, reg ${p.price:.2f})" if p.sale_price else ""
            )
            sizes_str = (
                ", ".join(
                    f"{s.size} ({s.stock_quantity} left)"
                    for s in p.sizes
                    if s.stock_quantity > 0
                )
                or "Out of stock"
            )
            cats = (
                ", ".join(c.name for c in p.categories) or p.product_type or "General"
            )
            lines.append(
                f"- [ID: {p.id}] {p.product_name} | Slug: {p.slug} | Category: {cats} | Color: {p.color or 'N/A'} | Price: {price_str} | Sizes: {sizes_str}"
            )
        return "\n".join(lines)
    finally:
        db.close()


@tool
def get_product_details(product_id: int) -> str:
    """Get detailed information, sizing stock, and customer reviews for a specific product ID."""
    db = get_db_session()
    try:
        p = db.query(Product).filter(Product.id == product_id).first()
        if not p:
            return f"Product with ID {product_id} was not found."

        price = _effective_price(p)
        sizes = (
            "\n  ".join(
                f"- Size {s.size}: {s.stock_quantity} in stock" for s in p.sizes
            )
            or "  No sizes listed."
        )
        reviews = (
            "\n  ".join(f'- {r.rating}/5 stars: "{r.content}"' for r in p.reviews[:5])
            or "  No reviews yet."
        )

        return (
            f"Product: {p.product_name} (ID: {p.id}, Slug: {p.slug})\n"
            f"Price: ${price:.2f} (Original: ${p.price:.2f})\n"
            f"Color: {p.color or 'N/A'} | Fit: {p.fit or 'N/A'}\n"
            f"Summary: {p.blurb or ''}\n"
            f"Description: {p.description or ''}\n"
            f"Inventory by Size:\n  {sizes}\n"
            f"Customer Reviews:\n  {reviews}"
        )
    finally:
        db.close()


@tool
def view_cart(config: RunnableConfig) -> str:
    """View all items currently in the logged-in customer's shopping cart and the total cost."""
    db = get_db_session()
    try:
        user = _resolve_user(db, config)
        if not user:
            return "User is not logged in (guest). Please provide a valid user_id or email to access the cart."

        cart = db.query(Cart).filter(Cart.user_id == user.uuid).first()
        if not cart or not cart.items:
            return f"Cart for {user.email} is currently empty."

        lines = [f"Shopping Cart for {user.email}:"]
        total = 0.0
        for item in cart.items:
            subtotal = item.price * item.quantity
            total += subtotal
            size_label = item.product_size.size if item.product_size else "N/A"
            prod_name = (
                item.product.product_name
                if item.product
                else f"Product #{item.product_id}"
            )
            lines.append(
                f"- {prod_name} (Product ID: {item.product_id}, Size: {size_label}) x{item.quantity} @ ${item.price:.2f} = ${subtotal:.2f}"
            )
        lines.append(f"Cart Total: ${total:.2f}")
        return "\n".join(lines)
    finally:
        db.close()


@tool
def add_to_cart(
    product_id: int, size: str, quantity: int = 1, config: RunnableConfig = None
) -> str:
    """Add a product of a specific size (e.g., S, M, L, XL) and quantity to the logged-in customer's cart."""
    if quantity <= 0:
        return "Quantity must be at least 1."
    db = get_db_session()
    try:
        user = _resolve_user(db, config)
        if not user:
            return "Cannot add to cart: user is not logged in (guest). Ask the user to log in or provide their account email/ID."

        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            return f"Product ID {product_id} not found."

        prod_size = (
            db.query(ProductSize)
            .filter(
                ProductSize.product_id == product_id,
                func.lower(ProductSize.size) == size.strip().lower(),
            )
            .first()
        )
        if not prod_size:
            available = ", ".join(s.size for s in product.sizes) or "none"
            return f"Size '{size}' is not available for {product.product_name}. Available sizes: {available}."

        if prod_size.stock_quantity < quantity:
            return f"Insufficient stock for {product.product_name} (Size {prod_size.size}). Only {prod_size.stock_quantity} left."

        cart = db.query(Cart).filter(Cart.user_id == user.uuid).first()
        if not cart:
            cart = Cart(user_id=user.uuid)
            db.add(cart)
            db.flush()

        unit_price = _effective_price(product)
        existing_item = (
            db.query(Cart_Item)
            .filter(
                Cart_Item.cart_id == cart.id,
                Cart_Item.product_id == product_id,
                Cart_Item.product_size_id == prod_size.size_id,
            )
            .first()
        )
        if existing_item:
            if prod_size.stock_quantity < existing_item.quantity + quantity:
                return f"Cannot add {quantity} more; you already have {existing_item.quantity} in cart and only {prod_size.stock_quantity} are in stock."
            existing_item.quantity += quantity
            existing_item.price = unit_price
        else:
            db.add(
                Cart_Item(
                    cart_id=cart.id,
                    product_id=product_id,
                    product_size_id=prod_size.size_id,
                    quantity=quantity,
                    price=unit_price,
                )
            )

        db.commit()
        return f"Added {quantity} x {product.product_name} (Size {prod_size.size}) at ${unit_price:.2f} each to {user.email}'s cart."
    finally:
        db.close()


@tool
def remove_from_cart(
    product_id: int, size: str = "", config: RunnableConfig = None
) -> str:
    """Remove a product (and optional specific size) from the logged-in customer's shopping cart."""
    db = get_db_session()
    try:
        user = _resolve_user(db, config)
        if not user:
            return "User is not logged in (guest)."

        cart = db.query(Cart).filter(Cart.user_id == user.uuid).first()
        if not cart or not cart.items:
            return "Your cart is already empty."

        removed = 0
        for item in list(cart.items):
            if item.product_id == product_id and (
                not size
                or (
                    item.product_size
                    and item.product_size.size.lower() == size.strip().lower()
                )
            ):
                db.delete(item)
                removed += 1

        if removed == 0:
            return f"No matching item for Product ID {product_id} (size '{size or 'any'}') was found in your cart."

        db.commit()
        return f"Removed {removed} item(s) for Product ID {product_id} from {user.email}'s cart."
    finally:
        db.close()


@tool
def checkout_cart(config: RunnableConfig) -> str:
    """Place an order for all items in the logged-in customer's cart, decrement inventory, and clear the cart."""
    db = get_db_session()
    try:
        user = _resolve_user(db, config)
        if not user:
            return "Cannot checkout: user is not logged in (guest)."

        cart = db.query(Cart).filter(Cart.user_id == user.uuid).first()
        if not cart or not cart.items:
            return "Your cart is empty—add items before checking out."

        # Verify stock before creating order
        for item in cart.items:
            if item.product_size and item.product_size.stock_quantity < item.quantity:
                return f"Checkout failed: '{item.product.product_name}' (Size {item.product_size.size}) only has {item.product_size.stock_quantity} left."

        order = Order(user_id=user.uuid)
        db.add(order)
        db.flush()
        total = 0.0
        for item in list(cart.items):
            db.add(
                OrderItem(
                    order_id=order.id,
                    product_id=item.product_id,
                    quantity=item.quantity,
                    unit_price=item.price,
                )
            )
            if item.product_size:
                item.product_size.stock_quantity -= item.quantity
            total += item.price * item.quantity
            db.delete(item)
        db.commit()
        return f"Order #{order.id} placed successfully for {user.email}! Total charged: ${total:.2f}."
    finally:
        db.close()


@tool
def get_my_orders(config: RunnableConfig) -> str:
    """Fetch the logged-in customer's past order history and item details."""
    db = get_db_session()
    try:
        user = _resolve_user(db, config)
        if not user:
            return "Cannot view orders: user is not logged in (guest)."
        orders = (
            db.query(Order)
            .filter(Order.user_id == user.uuid)
            .order_by(Order.created_at.desc())
            .limit(10)
            .all()
        )
        if not orders:
            return f"No past orders found for {user.email}."
        lines = [f"Order History for {user.email}:"]
        for o in orders:
            order_total = 0.0
            item_parts = []
            for oi in o.items:
                order_total += oi.unit_price * oi.quantity
                if oi.product:
                    item_parts.append(f"{oi.product.product_name} x{oi.quantity}")
                else:
                    item_parts.append(f"Product #{oi.product_id} x{oi.quantity}")
            date_str = (
                o.created_at.strftime("%Y-%m-%d %H:%M")
                if o.created_at
                else "Unknown date"
            )
            lines.append(
                f"- Order #{o.id} ({date_str}) | Est. Total: ${order_total:.2f} | Items: {', '.join(item_parts)}"
            )
        return "\n".join(lines)
    finally:
        db.close()


# Admin Tools below
@tool
def get_sales_summary() -> str:
    """[ADMIN ONLY] Get overall store revenue, total order count, average order value, and total units sold."""
    db = get_db_session()
    try:
        total_orders = db.query(func.count(Order.id)).scalar() or 0
        total_units = (
            db.query(func.coalesce(func.sum(OrderItem.quantity), 0)).scalar() or 0
        )
        total_revenue = (
            db.query(
                func.coalesce(
                    func.sum(
                        OrderItem.quantity
                        * func.coalesce(Product.sale_price, Product.price)
                    ),
                    0.0,
                )
            )
            .join(Product, OrderItem.product_id == Product.id)
            .scalar()
            or 0.0
        )
        aov = (total_revenue / total_orders) if total_orders > 0 else 0.0
        total_users = db.query(func.count(User.uuid)).scalar() or 0
        total_products = db.query(func.count(Product.id)).scalar() or 0
        return (
            f"Store Analytics Summary:\n"
            f"- Total Revenue: ${float(total_revenue):,.2f}\n"
            f"- Total Orders: {total_orders}\n"
            f"- Total Units Sold: {int(total_units)}\n"
            f"- Average Order Value (AOV): ${float(aov):,.2f}\n"
            f"- Registered Users: {total_users} | Active Catalog Products: {total_products}"
        )
    finally:
        db.close()


@tool
def get_top_selling_products(limit: int = 5) -> str:
    """[ADMIN ONLY] Get the top-selling products ranked by units sold and total revenue."""
    db = get_db_session()
    try:
        rows = (
            db.query(
                Product.id,
                Product.product_name,
                func.sum(OrderItem.quantity).label("units_sold"),
                func.sum(
                    OrderItem.quantity
                    * func.coalesce(Product.sale_price, Product.price)
                ).label("revenue"),
            )
            .join(OrderItem, OrderItem.product_id == Product.id)
            .group_by(Product.id, Product.product_name)
            .order_by(func.sum(OrderItem.quantity).desc())
            .limit(limit)
            .all()
        )
        if not rows:
            return "No sales data available yet."
        lines = [f"Top {len(rows)} Best-Selling Products:"]
        for idx, r in enumerate(rows, 1):
            lines.append(
                f"{idx}. {r.product_name} (ID: {r.id}) — {int(r.units_sold)} units sold | Revenue: ${float(r.revenue):,.2f}"
            )
        return "\n".join(lines)
    finally:
        db.close()


@tool
def get_low_stock_products(threshold: int = 5) -> str:
    """[ADMIN ONLY] List product sizes where stock_quantity is at or below the given threshold."""
    db = get_db_session()
    try:
        rows = (
            db.query(ProductSize, Product)
            .join(Product, ProductSize.product_id == Product.id)
            .filter(ProductSize.stock_quantity <= threshold)
            .order_by(ProductSize.stock_quantity.asc())
            .limit(25)
            .all()
        )
        if not rows:
            return f"All product sizes have more than {threshold} units in stock."
        lines = [f"Low Stock Alert (<= {threshold} units):"]
        for ps, prod in rows:
            lines.append(
                f"- {prod.product_name} (ID: {prod.id}) | Size: {ps.size} | Remaining Stock: {ps.stock_quantity}"
            )
        return "\n".join(lines)
    finally:
        db.close()


@tool
def search_store_policies(question: str) -> str:
    """Search official store policies for returns, exchanges, refunds, shipping rates/times, sizing, payment methods, promo codes, warranty, or customer support hours."""
    return policy_rag_store.retrieve(question, top_k=2)


CUSTOMER_TOOLS = [
    search_products,
    get_product_details,
    view_cart,
    add_to_cart,
    remove_from_cart,
    checkout_cart,
    get_my_orders,
    search_store_policies,
]

ADMIN_TOOLS = [
    search_products,
    get_product_details,
    get_sales_summary,
    get_top_selling_products,
    get_low_stock_products,
]
