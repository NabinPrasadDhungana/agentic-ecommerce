# Import all models to ensure they are known to the Base metadata
from .cart import Cart, Cart_Item
from .category import Category
from .order import Order, OrderItem
from .product import Product, ProductSize
from .review import Review
from .user import User

models_arr = [
    User,
    Review,
    Order,
    OrderItem,
    Product,
    ProductSize,
    Category,
    Cart,
    Cart_Item,
]
