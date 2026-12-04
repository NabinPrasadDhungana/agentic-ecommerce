from fastapi import APIRouter, Depends

from app.schemas.product_schemas import ProductResponse
from app.schemas.review_schemas import ReviewCreate, ReviewResponse
from app.schemas.user_schemas import UserResponse
from app.services.product_service import Product_Service
from app.services.review_service import Review_Service
from app.services.user_service import UserServices

product_router = APIRouter()


@product_router.get("/products")
def read_products(
    page: int = 0,
    limit: int = 10,
    category: str | None = None,
    type: str | None = None,
    sale: bool = False,
    sort: str | None = None,
    color: str | None = None,
    fit: str | None = None,
):
    return Product_Service.get_products(
        page, limit, category, type, sale, sort, color, fit
    )


@product_router.get("/products/{product_slug}", response_model=ProductResponse)
def read_product(product_slug: str):
    # Includes id, categories and sizes, which the product page needs to add to cart
    return Product_Service.get_product_response(product_slug)


@product_router.get(
    "/product/{product_slug}/review", response_model=list[ReviewResponse]
)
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
