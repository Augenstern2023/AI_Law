#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/06/05 10:45
# @File           : kinit_service_product.py
# @IDE            : PyCharm
# @desc           : pydantic 模型，用于数据库序列化操作

from pydantic import BaseModel, Field, ConfigDict
from core.data_types import DatetimeStr
from decimal import Decimal  # 这一行就是你缺少的，必须加上

class KinitServiceProduct(BaseModel):
    name: str = Field(..., title="服务名称")
    category: str = Field(..., title="分类")
    icon: str | None = Field(None, title="图标")
    description: str | None = Field(None, title="描述")
    cover_image: str | None = Field(None, title="封面图")
    tags: dict | None = Field(None, title="标签")
    original_price: Decimal = Field(0, title="原价")
    current_price: Decimal = Field(0, title="现价")
    price_unit: str = Field("次", title="计价单位")
    is_active: bool = Field(True, title="是否上架")
    sort_order: int = Field(0, title="排序")
    detail_content: str | None = Field(None, title="详情(富文本)")


class KinitServiceProductSimpleOut(KinitServiceProduct):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., title="编号")
    create_datetime: DatetimeStr = Field(..., title="创建时间")
    update_datetime: DatetimeStr = Field(..., title="更新时间")
