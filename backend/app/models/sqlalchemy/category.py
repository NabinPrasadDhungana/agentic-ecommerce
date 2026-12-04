from app.db import Base
from sqlalchemy import Column, Integer, String, Text
from sqlalchemy.orm import relationship

from .join_tables import product_categories


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)

    products = relationship(
        "Product", secondary=product_categories, back_populates="categories"
    )
