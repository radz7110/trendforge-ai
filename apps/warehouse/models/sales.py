"""TrendForge AI — Sales and return record models."""

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from apps.warehouse.models.base import BaseModel


class SalesRecord(BaseModel):
    """Daily aggregated sales record."""

    __tablename__ = "sales_records"

    product_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    sku: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    units_sold: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    revenue: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    discount_amount: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    channel: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    region: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    source_system: Mapped[str | None] = mapped_column(String(50), nullable=True)

    def __repr__(self) -> str:
        return (
            f"SalesRecord(sku={self.sku!r}, date={self.date}, "
            f"units={self.units_sold}, revenue={self.revenue})"
        )


class ReturnRecord(BaseModel):
    """Individual return/refund record."""

    __tablename__ = "return_records"

    sale_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    product_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    sku: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    order_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    return_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    return_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    return_reason_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    refund_amount: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    is_fraudulent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    fraud_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    customer_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewer_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    region: Mapped[str | None] = mapped_column(String(100), nullable=True)
    channel: Mapped[str | None] = mapped_column(String(50), nullable=True)

    def __repr__(self) -> str:
        return (
            f"ReturnRecord(sku={self.sku!r}, return_date={self.return_date}, "
            f"reason={self.return_reason!r}, fraudulent={self.is_fraudulent})"
        )
