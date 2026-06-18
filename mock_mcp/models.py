"""Pydantic models exposed through MCP tool schemas."""

from pydantic import BaseModel, Field


class OrderItem(BaseModel):
    product_name: str = Field(..., min_length=1)
    quantity: int = Field(..., gt=0)
