from typing import List

from fastapi import HTTPException

from app.db import get_db_session
from app.models.sqlalchemy import Product, Review
from app.schemas.review_schemas import ReviewCreate, ReviewResponse

db = get_db_session()


def _author_name(review: Review) -> str:
    author = review.author
    if author is None:
        return "Anonymous"
    name = f"{author.first_name or ''} {author.last_name or ''}".strip()
    return name or (author.email or "Anonymous").split("@")[0]


def _to_response(review: Review) -> ReviewResponse:
    return ReviewResponse(
        id=review.id,
        product_id=review.product_id,
        rating=review.rating,
        content=review.content,
        author=_author_name(review),
    )


def _get_product(slug: str) -> Product:
    product = db.query(Product).filter(Product.slug == slug).first()
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


class Review_Service:
    @staticmethod
    def get_reviews(slug: str) -> List[ReviewResponse]:
        product = _get_product(slug)
        reviews = (
            db.query(Review)
            .filter(Review.product_id == product.id)
            .order_by(Review.id.desc())
            .all()
        )
        return [_to_response(r) for r in reviews]

    @staticmethod
    def post_review(user_id, slug: str, body: ReviewCreate) -> ReviewResponse:
        product = _get_product(slug)
        review = Review(
            product_id=product.id,
            user_id=user_id,
            content=body.content,
            rating=body.rating,
        )
        db.add(review)
        db.commit()
        db.refresh(review)
        return _to_response(review)
