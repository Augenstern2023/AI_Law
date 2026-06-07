#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/06/05 21:31
# @File           : lawyer.py
# @IDE            : PyCharm
# @desc           : pydantic 模型，用于数据库序列化操作

from pydantic import BaseModel, Field, ConfigDict
from core.data_types import DatetimeStr
from decimal import Decimal  # 加上这一行

class Lawyer(BaseModel):
    name: str = Field(..., title="律师姓名")
    avatar: str = Field(..., title="头像URL")
    title: str = Field(..., title="职称（如：合伙人、资深执业律师）")
    experience_years: int = Field(0, title="执业年限")
    areas: str = Field(..., title="专业领域（以逗号分隔，如：交通事故,人身损害）")
    tags: list[str] | None = Field(None, title="擅长徽章（JSON格式数组，如['资深诉讼', '快速理赔']）")
    score: float = Field(5.0, title="星级评分")
    case_count: int = Field(0, title="累计代理案件量")
    success_rate: int = Field(100, title="历史胜率百分比")
    bio: str = Field(..., title="个人简历与执业背景介绍")
    consult_fee: float = Field(0.0, title="半小时线上咨询费用")
    is_active: bool = Field(True, title="是否启用（展示）")


class LawyerSimpleOut(Lawyer):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., title="编号")
    create_datetime: DatetimeStr = Field(..., title="创建时间")
    update_datetime: DatetimeStr = Field(..., title="更新时间")
