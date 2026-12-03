from pydantic import BaseModel, Field


class ReviewCreate(BaseModel):
    rating: int = Field(..., ge=1, le=5, description="Stars, 1-5", example=5)
    content: str = Field(
        ..., min_length=1, max_length=2000, description="The review text", example="Great shoes!"
    )


class ReviewResponse(BaseModel):
    id: int = Field(..., example=1)
    product_id: int = Field(..., example=55)
    rating: int = Field(..., ge=1, le=5, example=5)
    content: str = Field(..., example="Great shoes!")
    author: str = Field(..., description="Display name of the reviewer", example="Alex Morgan")
