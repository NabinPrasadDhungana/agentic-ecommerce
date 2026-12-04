from pydantic import BaseModel, Field


class ReviewCreate(BaseModel):
    rating: int = Field(
        ..., ge=1, le=5, description="Stars, 1-5", json_schema_extra={"example": 5}
    )
    content: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="The review text",
        json_schema_extra={"example": "Great shoes!"},
    )


class ReviewResponse(BaseModel):
    id: int = Field(..., json_schema_extra={"example": 1})
    product_id: int = Field(..., json_schema_extra={"example": 55})
    rating: int = Field(..., ge=1, le=5, json_schema_extra={"example": 5})
    content: str = Field(..., json_schema_extra={"example": "Great shoes!"})
    author: str = Field(
        ...,
        description="Display name of the reviewer",
        json_schema_extra={"example": "Alex Morgan"},
    )
