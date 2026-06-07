#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/06/05 21:31
# @File           : legal_document.py
# @IDE            : PyCharm
# @desc           : pydantic 模型，用于数据库序列化操作

from pydantic import BaseModel, Field, ConfigDict
from core.data_types import DatetimeStr
from decimal import Decimal  # 加上这一行


class LegalDocument(BaseModel):
    user_id: int = Field(..., title="购买用户ID")
    case_id: int | None = Field(None, title="关联的事故记录ID")
    doc_type: str = Field(..., title="文书模板标签（如 settlement / claim）")
    title: str = Field(..., title="文书实例标题")
    input_variables: dict = Field(..., title="生成该文书时用户输入的变量KV对象")
    generated_content: str = Field(..., title="AI引擎或模板填充组装生成的最终文书 Markdown 纯文本")
    price: Decimal = Field(0.0, title="文书单价")
    payment_status: str = Field("unpaid", title="支付状态: unpaid未付 / paid已付")


class LegalDocumentSimpleOut(LegalDocument):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., title="编号")
    create_datetime: DatetimeStr = Field(..., title="创建时间")
    update_datetime: DatetimeStr = Field(..., title="更新时间")
