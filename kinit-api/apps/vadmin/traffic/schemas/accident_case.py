#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/06/05 21:31
# @File           : accident_case.py
# @IDE            : PyCharm
# @desc           : pydantic 模型，用于数据库序列化操作

from pydantic import BaseModel, Field, ConfigDict
from core.data_types import DatetimeStr
from datetime import datetime
from decimal import Decimal  # 加上这一行


class AccidentCase(BaseModel):
    user_id: int = Field(..., title="关联的客户端用户ID")
    images: dict = Field([], title="事故现场、认定书、伤情照片URL列表")
    accident_time: datetime = Field(default_factory=datetime.now, title="事故发生时间")
    accident_location: str = Field(..., title="事故发生的具体地点路段")
    accident_type: str = Field(..., title="事故类型（如：追尾、侧撞、机动车与行人）")
    user_role: str = Field(..., title="当事人在事故中的角色地位")
    has_injury: str = Field(..., title="是否有人员伤亡情况描述")
    duty_type: str = Field(..., title="交警部门责任认定现状")
    description: str = Field(..., title="事故经过自述详情")
    insurance_info: str | None = Field(None, title="双方保险承保信息说明")
    status: str = Field("analyzing", title="AI研判状态: analyzing进行中 / completed分析成功 / failed分析失败")
    ai_report: dict | None = Field(None, title="AI核心引擎输出的标准化JSON研判报告")
    error_msg: str | None = Field(None, title="若大模型生成或解析异常，则保留错误提示")


class AccidentCaseSimpleOut(AccidentCase):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., title="编号")
    create_datetime: DatetimeStr = Field(..., title="创建时间")
    update_datetime: DatetimeStr = Field(..., title="更新时间")
