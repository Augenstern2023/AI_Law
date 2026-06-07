# kinit-api/apps/vadmin/service/models/service.py
from core.database import Base
from db.db_base import BaseModel
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Text, Boolean, Integer, JSON, DECIMAL


class KinitServiceProduct(BaseModel, Base):
    __tablename__ = "kinit_service_product"

    name: Mapped[str] = mapped_column(String(100), nullable=False, comment="服务名称")
    category: Mapped[str] = mapped_column(String(50), nullable=False, comment="分类")
    icon: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="图标")
    description: Mapped[str | None] = mapped_column(Text, nullable=True, comment="描述")
    cover_image: Mapped[str | None] = mapped_column(String(500), nullable=True, comment="封面图")
    tags: Mapped[str | None] = mapped_column(JSON, nullable=True, comment="标签")
    original_price: Mapped[float] = mapped_column(DECIMAL(10,2), default=0, comment="原价")
    current_price: Mapped[float] = mapped_column(DECIMAL(10,2), default=0, comment="现价")
    price_unit: Mapped[str] = mapped_column(String(20), default="次", comment="计价单位")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否上架")
    sort_order: Mapped[int] = mapped_column(Integer, default=0, comment="排序")
    detail_content: Mapped[str | None] = mapped_column(Text, nullable=True, comment="详情(富文本)")