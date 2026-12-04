from app.db import Base
from sqlalchemy import Column, ForeignKey, Integer, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship


class Review(Base):
    __tablename__ = "reviews"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey("products.id"))
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.uuid"), nullable=False)
    content = Column(Text, nullable=False)
    rating = Column(Integer, nullable=False)

    product = relationship("Product", back_populates="reviews")
    author = relationship("User", back_populates="reviews")
