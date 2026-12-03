from typing import List

from fastapi import APIRouter, FastAPI, HTTPException, Query, Path, Depends
from fastapi.responses import JSONResponse
from app.schemas.product_schemas import ProductBase, ProductResponse
from app.schemas.review_schemas import ReviewCreate, ReviewResponse
from app.schemas.user_schemas import UserResponse
from app.models.sqlalchemy import Product
from app.services.product_service import Product_Service
from app.services.review_service import Review_Service
from app.services.user_service import UserServices
product_router = APIRouter()

@product_router.get("/products")
def read_products(
    page: int = 0,
    limit: int = 10,
    category: str = None,
    type: str = None,
    sale: bool = False,
    sort: str = None,
):
    return Product_Service.get_products(page, limit, category, type, sale, sort)

@product_router.get("/products/{product_slug}", response_model=ProductResponse)
def read_product(product_slug: str):
    # Includes id, categories and sizes, which the product page needs to add to cart
    return Product_Service.get_product_response(product_slug)

@product_router.post("/product/{product_slug}/cart")
def add_product_to_cart(product_slug: str):
    #Implement product/cart logic
    return {"message": "Product added to cart", "product_id": product_id}

@product_router.get("/product/{product_slug}/review", response_model=List[ReviewResponse])
def read_reviews(product_slug: str):
    """List the reviews for a product, newest first."""
    return Review_Service.get_reviews(product_slug)

@product_router.post("/product/{product_slug}/review", response_model=ReviewResponse)
def post_review_product(
    product_slug: str,
    body: ReviewCreate,
    user: UserResponse = Depends(UserServices.get_current_user),
):
    """Post a review for a product as the logged-in user."""
    return Review_Service.post_review(user.id, product_slug, body)
